"""
hypothesis_engine.py
=====================
Addresses the reported failure: "generates generic responses instead of
concrete, distinct hypotheses."

Root causes that usually produce generic output from a small local model:
  1. The prompt asks an open-ended question ("find bugs in this system")
     instead of a narrow, structured one. Small models default to vague
     generalities when the task is unconstrained.
  2. The prompt doesn't include the actual code/logic being analyzed, so
     the model has nothing concrete to ground a claim in.
  3. Nothing checks whether consecutive outputs are near-duplicates of each
     other, so the same generic sentence gets accepted repeatedly.

This engine fixes all three:
  - A fixed taxonomy of vulnerability categories is iterated per component,
    one focused prompt per (component, category) pair.
  - The component's actual code/description is embedded in the prompt and
    the model is instructed to name a specific field, function or line.
  - A similarity check rejects/retries hypotheses that are near-duplicates
    of ones already produced in the same run.
  - Every hypothesis is emitted in the exact 9-field structure required by
    the project spec, with status always starting as UNVERIFIED.
"""

from __future__ import annotations
import difflib
import time
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from typing import Optional

from llm_backend import LLMBackend


class VulnerabilityCategory(str, Enum):
    RACE_CONDITION = "race_condition"
    TRANSACTION_ATOMICITY = "transaction_atomicity"
    STATE_INCONSISTENCY = "state_inconsistency"
    INPUT_VALIDATION_GAP = "input_validation_gap"
    PRIVILEGE_BOUNDARY = "privilege_boundary"
    RESOURCE_DUPLICATION = "resource_duplication"
    NUMERIC_BOUNDARY = "numeric_boundary"          # overflow/underflow/negative values
    REPLAY_OR_IDEMPOTENCY = "replay_or_idempotency"
    INTERRUPTED_OPERATION = "interrupted_operation"  # crash/disconnect mid-transaction
    CROSS_SYSTEM_ASSUMPTION = "cross_system_assumption"  # one module assumes another validated something


CATEGORY_PROMPTS: dict[VulnerabilityCategory, str] = {
    VulnerabilityCategory.RACE_CONDITION:
        "Could two near-simultaneous operations on this component interleave in a way "
        "that violates an invariant (e.g. double-spend, double-apply)?",
    VulnerabilityCategory.TRANSACTION_ATOMICITY:
        "If this operation is interrupted partway (crash, network drop, force-quit) after "
        "step 1 but before step 2, does the system end in an inconsistent state?",
    VulnerabilityCategory.STATE_INCONSISTENCY:
        "Is there a state this component can reach that the rest of the system does not "
        "expect or handle (e.g. negative count, orphaned reference, impossible combination)?",
    VulnerabilityCategory.INPUT_VALIDATION_GAP:
        "Is there a field or parameter here that is used before its range, type or "
        "ownership is actually checked?",
    VulnerabilityCategory.PRIVILEGE_BOUNDARY:
        "Does this component check WHO is performing the action, or only WHAT the action is?",
    VulnerabilityCategory.RESOURCE_DUPLICATION:
        "Could retrying, resubmitting, or duplicating a request cause a resource/reward "
        "to be granted more than once?",
    VulnerabilityCategory.NUMERIC_BOUNDARY:
        "What happens at this component's numeric edges: zero, negative, max value, or "
        "a value larger than any UI would normally allow?",
    VulnerabilityCategory.REPLAY_OR_IDEMPOTENCY:
        "If the exact same request is sent twice, is the second one detected and rejected, "
        "or does it apply again?",
    VulnerabilityCategory.INTERRUPTED_OPERATION:
        "If the client disconnects or the process is killed mid-operation here, what state "
        "is left behind, and is it recoverable or exploitable?",
    VulnerabilityCategory.CROSS_SYSTEM_ASSUMPTION:
        "What does this component assume some OTHER component already validated — and is "
        "that assumption actually guaranteed?",
}


class HypothesisStatus(str, Enum):
    UNVERIFIED = "unverified"
    VALIDATION_IN_PROGRESS = "validation_in_progress"
    CONFIRMED = "confirmed"
    REFUTED = "refuted"


@dataclass
class ComponentSpec:
    """What the engine is analyzing. code_excerpt grounds the model in specifics."""
    name: str
    description: str
    code_excerpt: str = ""          # actual source, truncated to what's relevant
    related_components: list[str] = field(default_factory=list)


@dataclass
class Hypothesis:
    """Mirrors the 9 required fields from the project spec, in order."""
    id: str
    hypothesis: str
    affected_component: str
    expected_invariant: str
    preconditions: list[str]
    evidence_for: list[str]
    evidence_against: list[str]
    validation_method: str
    status: HypothesisStatus
    confidence: float               # 0.0-1.0, model's self-reported confidence, NOT a guarantee
    category: VulnerabilityCategory
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict:
        d = asdict(self)
        d["status"] = self.status.value
        d["category"] = self.category.value
        return d


GENERIC_PHRASES = [
    "there might be some issues", "could be a problem", "should be reviewed",
    "may need attention", "general vulnerability", "could potentially be exploited",
    "there may be bugs", "needs further review",
]


class HypothesisEngine:
    def __init__(self, backend: LLMBackend, similarity_threshold: float = 0.72):
        self.backend = backend
        self.similarity_threshold = similarity_threshold
        self._seen_texts: list[str] = []  # all accepted hypothesis texts this run, for dedup

    # ---- public API -----------------------------------------------------

    def generate_for_component(
        self,
        component: ComponentSpec,
        categories: Optional[list[VulnerabilityCategory]] = None,
        max_attempts_per_category: int = 2,
    ) -> list[Hypothesis]:
        """
        Produces at most one hypothesis per requested category for this
        component (skipping categories where the model can't produce a
        concrete, non-duplicate answer after retrying).
        """
        categories = categories or list(VulnerabilityCategory)
        results: list[Hypothesis] = []

        for category in categories:
            hyp = self._generate_one(component, category, max_attempts_per_category)
            if hyp is not None:
                results.append(hyp)
                self._seen_texts.append(hyp.hypothesis)

        return results

    # ---- internals --------------------------------------------------------

    def _generate_one(
        self, component: ComponentSpec, category: VulnerabilityCategory, max_attempts: int
    ) -> Optional[Hypothesis]:
        for attempt in range(max_attempts):
            raw = self._call_model(component, category, discourage_generic=(attempt > 0))
            if raw is None:
                continue
            if self._is_generic(raw.get("hypothesis", "")):
                continue
            if self._is_near_duplicate(raw.get("hypothesis", "")):
                continue
            if not self._has_minimum_specificity(raw, component):
                continue
            return self._to_hypothesis(raw, component, category)
        return None

    def _call_model(self, component: ComponentSpec, category: VulnerabilityCategory,
                     discourage_generic: bool) -> Optional[dict]:
        system = (
            "You are a security-focused code auditor. You analyze ONE specific component "
            "for ONE specific class of issue at a time. You must name a concrete field, "
            "function, or code path — never a vague generality. If you cannot find a "
            "concrete issue of this specific type in this specific component, say so "
            "honestly by setting \"no_issue_found\": true rather than inventing one."
        )
        generic_warning = (
            "\nYour previous answer was too generic (e.g. 'there might be issues'). "
            "This time you MUST name a specific field, function, or line from the code shown."
            if discourage_generic else ""
        )
        user = f"""Component: {component.name}
Description: {component.description}
Related components: {', '.join(component.related_components) or 'none listed'}

Code excerpt:
```
{component.code_excerpt or '(no code excerpt provided — reason from the description only, and lower your confidence accordingly)'}
```

Question for this analysis pass ({category.value}):
{CATEGORY_PROMPTS[category]}
{generic_warning}

Respond as JSON with exactly these keys:
{{
  "no_issue_found": false,
  "hypothesis": "one concrete sentence naming a specific field/function/path",
  "mechanism": "how it could go wrong, step by step",
  "preconditions": ["list", "of", "conditions that must hold"],
  "evidence_for": ["concrete things in the code/description supporting this"],
  "evidence_against": ["reasons this might NOT be exploitable, if any"],
  "validation_method": "a safe, specific way to test this in an authorized/owned environment",
  "confidence": 0.0
}}"""
        parsed = self.backend.complete_json(system, user, max_tokens=500, temperature=0.5)
        if parsed is None or parsed.get("no_issue_found"):
            return None
        return parsed

    @staticmethod
    def _is_generic(text: str) -> bool:
        low = text.lower()
        return any(phrase in low for phrase in GENERIC_PHRASES) or len(text.strip()) < 25

    def _is_near_duplicate(self, text: str) -> bool:
        for prior in self._seen_texts:
            ratio = difflib.SequenceMatcher(None, text.lower(), prior.lower()).ratio()
            if ratio >= self.similarity_threshold:
                return True
        return False

    @staticmethod
    def _has_minimum_specificity(raw: dict, component: ComponentSpec) -> bool:
        """
        Cheap heuristic: a concrete hypothesis about a code component should
        usually reference SOME identifier-looking token (snake_case/camelCase
        word, or a word that appears in the code excerpt). This is not a proof
        of quality — just a filter against pure prose with no grounding.
        """
        text = raw.get("hypothesis", "")
        has_identifier_shape = any(
            tok for tok in text.replace(".", " ").split()
            if ("_" in tok or any(c.isupper() for c in tok[1:])) and tok.isidentifier() is False and len(tok) > 3
        )
        mentions_code_token = bool(component.code_excerpt) and any(
            tok in component.code_excerpt for tok in text.split() if len(tok) > 5
        )
        return has_identifier_shape or mentions_code_token or bool(component.code_excerpt) is False

    @staticmethod
    def _to_hypothesis(raw: dict, component: ComponentSpec, category: VulnerabilityCategory) -> Hypothesis:
        return Hypothesis(
            id=str(uuid.uuid4()),
            hypothesis=raw.get("hypothesis", "").strip(),
            affected_component=component.name,
            expected_invariant=raw.get("mechanism", "").strip(),
            preconditions=list(raw.get("preconditions", [])),
            evidence_for=list(raw.get("evidence_for", [])),
            evidence_against=list(raw.get("evidence_against", [])),
            validation_method=raw.get("validation_method", "").strip(),
            status=HypothesisStatus.UNVERIFIED,
            confidence=float(raw.get("confidence", 0.3)),
            category=category,
        )
