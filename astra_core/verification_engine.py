"""
verification_engine.py
========================
Turns an UNVERIFIED Hypothesis into CONFIRMED or REFUTED. This is the module
that enforces "never report an untested hypothesis as a discovered bug."

Two verification paths:
  - Static re-check: re-derive the hypothesis from the code a second time,
    independently, and require agreement (reduces single-pass hallucination).
  - Live check: requires ScopeGate authorization. STATIC_AUDIT-only scopes
    can never reach this path; LIVE_POC always requires fresh per-action
    confirmation regardless of prior scope.

A test_runner callback is injected rather than hardcoded, since the actual
mechanics of "run this against the game" are project-specific and must be
supplied by the user for their own authorized environment.
"""

from __future__ import annotations
from dataclasses import dataclass
from typing import Callable, Optional

from hypothesis_engine import Hypothesis, HypothesisStatus, ComponentSpec, HypothesisEngine
from llm_backend import LLMBackend
from scope_gate import ScopeGate, ActionClass, AuthorizationResult


@dataclass
class VerificationResult:
    hypothesis_id: str
    new_status: HypothesisStatus
    reasoning: str
    evidence: list[str]


# Signature the user supplies: given a hypothesis + its validation_method,
# actually run the safe check in their owned/authorized environment and
# return (success: bool, observed_evidence: str).
TestRunner = Callable[[Hypothesis], tuple[bool, str]]


class VerificationEngine:
    def __init__(self, backend: LLMBackend, hypothesis_engine: HypothesisEngine, scope_gate: ScopeGate):
        self.backend = backend
        self.hypothesis_engine = hypothesis_engine
        self.scope_gate = scope_gate

    def static_recheck(self, hypothesis: Hypothesis, component: ComponentSpec) -> VerificationResult:
        """
        Independent second pass: re-derive a hypothesis for the same
        (component, category) and check whether it substantively agrees.
        This catches single-pass confabulation without needing a live system.
        """
        recheck = self.hypothesis_engine._generate_one(component, hypothesis.category, max_attempts=2)
        if recheck is None:
            return VerificationResult(
                hypothesis.id, HypothesisStatus.UNVERIFIED,
                "Independent re-derivation found no concrete issue; original hypothesis not corroborated.",
                [],
            )
        system = (
            "Compare two security hypotheses about the same code component and category. "
            "Judge ONLY whether they describe the same underlying mechanism, even if worded "
            "differently. Respond as JSON: {\"agree\": bool, \"reasoning\": str}"
        )
        user = f"Hypothesis A: {hypothesis.hypothesis}\nHypothesis B: {recheck.hypothesis}"
        parsed = self.backend.complete_json(system, user, max_tokens=200)
        if parsed and parsed.get("agree"):
            return VerificationResult(
                hypothesis.id, HypothesisStatus.VALIDATION_IN_PROGRESS,
                f"Independent re-derivation corroborates the mechanism: {parsed.get('reasoning', '')}",
                [recheck.hypothesis],
            )
        return VerificationResult(
            hypothesis.id, HypothesisStatus.UNVERIFIED,
            "Independent re-derivation did not corroborate the original hypothesis.",
            [recheck.hypothesis],
        )

    def live_verify(
        self,
        hypothesis: Hypothesis,
        scope_id: str,
        test_runner: TestRunner,
        is_state_changing: bool,
        user_confirmed_this_action: bool = False,
    ) -> VerificationResult:
        """
        Runs the actual test. For a state-changing PoC (is_state_changing=True),
        user_confirmed_this_action must be True and is checked against ScopeGate
        per-action — a previously declared scope is never sufficient on its own.
        """
        action = ActionClass.LIVE_POC if is_state_changing else ActionClass.LIVE_PROBE

        if is_state_changing:
            auth: AuthorizationResult = self.scope_gate.confirm_live_poc(
                scope_id, description=hypothesis.hypothesis, user_confirmed=user_confirmed_this_action
            )
        else:
            auth = self.scope_gate.check(scope_id, action)

        if not auth.allowed:
            return VerificationResult(
                hypothesis.id, hypothesis.status,
                f"Verification blocked: {auth.reason}",
                [],
            )

        success, evidence = test_runner(hypothesis)
        new_status = HypothesisStatus.CONFIRMED if success else HypothesisStatus.REFUTED
        return VerificationResult(
            hypothesis.id, new_status,
            f"Live test executed under authorized scope; result: {'reproduced' if success else 'not reproduced'}.",
            [evidence],
        )
