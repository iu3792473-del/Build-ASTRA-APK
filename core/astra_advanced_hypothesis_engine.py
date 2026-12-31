"""Generate prioritized, non-operational security hypotheses."""
import json
from .astra_advanced_llm_backend import LlamaCppBackend

TECHNIQUES = [
    ("business_logic", "Business-logic invariant mismatch",
     "Compare displayed rules with observed state transitions; look for inconsistent validation."),
    ("authorization", "Authorization boundary inconsistency",
     "Check whether the UI exposes actions that should be restricted; do not attempt bypass."),
    ("race_condition", "Race-condition / concurrency risk",
     "Look for duplicate or conflicting state updates in supplied logs or local simulations."),
    ("replay_stale_state", "Replay or stale-state acceptance risk",
     "Compare repeated observations and version/state identifiers for unexpected acceptance."),
    ("transaction_consistency", "Transaction consistency failure",
     "Check whether related inventory, balance, and mission states remain mutually consistent."),
    ("trust_boundary", "Client/server trust-boundary weakness",
     "Identify security-sensitive values that appear to be trusted from client-visible state."),
    ("session_lifecycle", "Session lifecycle weakness",
     "Review observable login/logout/session expiry behavior without collecting secrets."),
    ("cross_system_state", "Cross-system state desynchronization",
     "Compare related subsystems for inconsistent state after ordinary user actions."),
]

class AdvancedHypothesisEngine:
    def __init__(self, backend=None):
        self.backend = backend or LlamaCppBackend()

    def generate(self, objective, observations=None):
        observations = observations or {}
        prompt = (
            "Act as a defensive game security researcher. Generate concise, "
            "testable hypotheses from the supplied observations. Do not provide "
            "instructions to break into live systems, bypass access controls, "
            "steal tokens, or change real accounts/currency. Return analysis only.\\n"
            f"Objective: {objective}\\n"
            f"Observations: {json.dumps(observations, ensure_ascii=False)[:5000]}\\n"
            "For each hypothesis include: title, rationale, evidence_needed, "
            "safe_local_test, confidence (low/medium/high)."
        )
        model_result = self.backend.generate(prompt) if self.backend.available() else None
        items = []
        for key, title, rationale in TECHNIQUES:
            items.append({
                "id": key, "title": title, "rationale": rationale,
                "evidence_needed": "Relevant screenshots, user-visible state changes, or local test logs.",
                "safe_local_test": "Reproduce only with a local mock fixture or authorized staging environment.",
                "confidence": "low", "status": "unverified"
            })
        return {
            "objective": objective,
            "hypotheses": items,
            "model_assistance": (model_result or {"status": "not_configured"}),
            "note": "Technique classes are research leads, not confirmed vulnerabilities."
        }
