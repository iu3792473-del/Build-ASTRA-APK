"""
traffic_analysis_engine.py
============================
Analyzes captured network traffic (HAR export from mitmproxy/Burp Suite,
or mitmproxy's own JSON flow export) from YOUR OWN game, played as a normal
player. Produces the same structured Hypothesis objects as
hypothesis_engine.py, but grounded in REAL request/response pairs instead
of source code.

This is the client-side black-box counterpart to hypothesis_engine.py:
  - hypothesis_engine.py: you have the server source -> audit the code.
  - traffic_analysis_engine.py: you only have what the client sends/receives
    -> audit the protocol as observed.

Usage requires a scope_id already authorized as OWNED_PROJECT or
AUTHORIZED_BOUNTY via ScopeGate — this module refuses to run against a
STATIC_ONLY or undeclared scope, since analyzing live traffic implies you
captured it by actually playing the target system.
"""

from __future__ import annotations
import json
import time
import uuid
from dataclasses import dataclass, field
from typing import Optional
from urllib.parse import urlparse

from llm_backend import LLMBackend
from hypothesis_engine import Hypothesis, HypothesisStatus, VulnerabilityCategory, GENERIC_PHRASES
from scope_gate import ScopeGate, ActionClass

import difflib


@dataclass
class CapturedExchange:
    """One request/response pair, normalized from HAR or mitmproxy JSON."""
    method: str
    url: str
    request_headers: dict
    request_body: Optional[str]
    status_code: int
    response_headers: dict
    response_body: Optional[str]
    timestamp: float = field(default_factory=time.time)

    @property
    def endpoint(self) -> str:
        return urlparse(self.url).path or self.url


# Categories most relevant to observed-traffic analysis (a subset of the
# full taxonomy — things you literally cannot see without server source,
# like PRIVILEGE_BOUNDARY internals, are judged only from externally
# visible symptoms, e.g. "no auth header checked on a sensitive endpoint").
TRAFFIC_CATEGORIES = [
    VulnerabilityCategory.INPUT_VALIDATION_GAP,
    VulnerabilityCategory.NUMERIC_BOUNDARY,
    VulnerabilityCategory.REPLAY_OR_IDEMPOTENCY,
    VulnerabilityCategory.PRIVILEGE_BOUNDARY,
    VulnerabilityCategory.STATE_INCONSISTENCY,
    VulnerabilityCategory.CROSS_SYSTEM_ASSUMPTION,
]


def load_har(path: str) -> list[CapturedExchange]:
    """Parse a standard HAR export (Burp Suite, Chrome DevTools, mitmproxy --export har)."""
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    exchanges = []
    for entry in data.get("log", {}).get("entries", []):
        req = entry["request"]
        res = entry["response"]
        exchanges.append(CapturedExchange(
            method=req.get("method", ""),
            url=req.get("url", ""),
            request_headers={h["name"]: h["value"] for h in req.get("headers", [])},
            request_body=(req.get("postData") or {}).get("text"),
            status_code=res.get("status", 0),
            response_headers={h["name"]: h["value"] for h in res.get("headers", [])},
            response_body=(res.get("content") or {}).get("text"),
        ))
    return exchanges


def load_mitmproxy_json(path: str) -> list[CapturedExchange]:
    """Parse mitmproxy's `mitmdump -w flows.json`-style flow export (one JSON object per line)."""
    exchanges = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            flow = json.loads(line)
            req, res = flow.get("request", {}), flow.get("response", {})
            exchanges.append(CapturedExchange(
                method=req.get("method", ""),
                url=req.get("url", ""),
                request_headers=req.get("headers", {}),
                request_body=req.get("content"),
                status_code=res.get("status_code", 0),
                response_headers=res.get("headers", {}),
                response_body=res.get("content"),
            ))
    return exchanges


class TrafficAnalysisEngine:
    def __init__(self, backend: LLMBackend, scope_gate: ScopeGate, similarity_threshold: float = 0.72):
        self.backend = backend
        self.scope_gate = scope_gate
        self.similarity_threshold = similarity_threshold
        self._seen_texts: list[str] = []

    def analyze(
        self,
        exchanges: list[CapturedExchange],
        scope_id: str,
        categories: Optional[list[VulnerabilityCategory]] = None,
        only_interesting: bool = True,
    ) -> list[Hypothesis]:
        """
        Groups exchanges by endpoint and runs one focused pass per
        (endpoint, category). Requires scope_id to already be authorized
        for at least LIVE_PROBE (read-only) — this is analysis of data you
        already captured, not a new live action, but we still refuse to run
        against an undeclared/static-only scope as a safety backstop.
        """
        auth = self.scope_gate.check(scope_id, ActionClass.LIVE_PROBE)
        if not auth.allowed:
            raise PermissionError(f"Traffic analysis refused: {auth.reason}")

        categories = categories or TRAFFIC_CATEGORIES
        by_endpoint: dict[str, list[CapturedExchange]] = {}
        for ex in exchanges:
            by_endpoint.setdefault(ex.endpoint, []).append(ex)

        if only_interesting:
            by_endpoint = {k: v for k, v in by_endpoint.items() if self._looks_interesting(k, v)}

        results: list[Hypothesis] = []
        for endpoint, exs in by_endpoint.items():
            for category in categories:
                hyp = self._generate_one(endpoint, exs, category)
                if hyp is not None:
                    results.append(hyp)
                    self._seen_texts.append(hyp.hypothesis)
        return results

    @staticmethod
    def _looks_interesting(endpoint: str, exchanges: list[CapturedExchange]) -> bool:
        """Cheap pre-filter so the model isn't run against static assets, images, etc."""
        keywords = ("wallet", "currency", "balance", "purchase", "buy", "trade", "inventory",
                    "reward", "claim", "login", "auth", "session", "token", "transfer",
                    "gift", "redeem", "admin", "upgrade", "vehicle", "item")
        if any(k in endpoint.lower() for k in keywords):
            return True
        # Also keep anything with a non-GET method — state-changing calls matter most.
        return any(ex.method.upper() != "GET" for ex in exchanges)

    def _generate_one(self, endpoint: str, exchanges: list[CapturedExchange],
                       category: VulnerabilityCategory) -> Optional[Hypothesis]:
        sample = exchanges[:3]  # cap prompt size for a small local model
        exchange_text = "\n---\n".join(
            f"{ex.method} {ex.url}\n"
            f"Request body: {ex.request_body or '(none)'}\n"
            f"Response status: {ex.status_code}\n"
            f"Response body: {(ex.response_body or '(none)')[:500]}"
            for ex in sample
        )

        from hypothesis_engine import CATEGORY_PROMPTS
        system = (
            "You are a black-box security analyst. You only see network traffic captured "
            "from the client side of an authorized test account — you have NO server source "
            "code. Only claim something that is directly observable in the traffic shown. "
            "If the traffic doesn't support a concrete claim of this category, set "
            "\"no_issue_found\": true."
        )
        user = f"""Endpoint: {endpoint}
Observed exchanges (captured via proxy during authorized testing of our own system):
{exchange_text}

Question ({category.value}): {CATEGORY_PROMPTS[category]}

Respond as JSON:
{{
  "no_issue_found": false,
  "hypothesis": "one concrete sentence naming the specific endpoint/parameter observed",
  "mechanism": "what in the observed traffic suggests this",
  "preconditions": ["..."],
  "evidence_for": ["quote or paraphrase specific values/fields seen in the traffic above"],
  "evidence_against": ["..."],
  "validation_method": "a safe way to test this further on our own authorized test account",
  "confidence": 0.0
}}"""
        parsed = self.backend.complete_json(system, user, max_tokens=500, temperature=0.5)
        if parsed is None or parsed.get("no_issue_found"):
            return None
        text = parsed.get("hypothesis", "")
        if len(text.strip()) < 25 or any(p in text.lower() for p in GENERIC_PHRASES):
            return None
        if any(difflib.SequenceMatcher(None, text.lower(), prior.lower()).ratio() >= self.similarity_threshold
               for prior in self._seen_texts):
            return None

        return Hypothesis(
            id=str(uuid.uuid4()),
            hypothesis=text.strip(),
            affected_component=endpoint,
            expected_invariant=parsed.get("mechanism", "").strip(),
            preconditions=list(parsed.get("preconditions", [])),
            evidence_for=list(parsed.get("evidence_for", [])),
            evidence_against=list(parsed.get("evidence_against", [])),
            validation_method=parsed.get("validation_method", "").strip(),
            status=HypothesisStatus.UNVERIFIED,
            confidence=float(parsed.get("confidence", 0.3)),
            category=category,
        )
