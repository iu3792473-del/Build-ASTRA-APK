"""Deterministic PoC runner for local mock fixtures only; no network support."""
from .astra_advanced_scope_gate import AdvancedScopeGate

class SafeLocalPoCRunner:
    def __init__(self, gate=None):
        self.gate = gate or AdvancedScopeGate()

    def run(self, scenario, fixture):
        self.gate.require(mode="local_simulation", target="local_fixture",
                          action="simulate", network=False)
        if not isinstance(fixture, dict):
            raise TypeError("fixture must be a dictionary")
        # Deliberately limited to synthetic data and invariant checks.
        checks = []
        if scenario == "duplicate_transaction":
            count = int(fixture.get("transaction_count", 0))
            expected_max = int(fixture.get("expected_max_transactions", 1))
            checks.append({
                "check": "transaction_count_within_expected_limit",
                "expected": f"<= {expected_max}", "actual": count,
                "passed": count <= expected_max
            })
        elif scenario == "inventory_balance_consistency":
            inv = int(fixture.get("inventory_value", 0))
            ledger = int(fixture.get("ledger_value", 0))
            checks.append({
                "check": "inventory_matches_ledger",
                "expected": ledger, "actual": inv, "passed": inv == ledger
            })
        elif scenario == "mission_state_consistency":
            claimed = bool(fixture.get("claimed", False))
            completed = bool(fixture.get("completed", False))
            checks.append({
                "check": "claim_requires_completion",
                "expected": "claimed implies completed",
                "actual": {"claimed": claimed, "completed": completed},
                "passed": (not claimed) or completed
            })
        else:
            raise ValueError("Unknown local scenario.")
        return {"scenario": scenario, "checks": checks,
                "finding_candidate": any(not c["passed"] for c in checks),
                "execution_scope": "local synthetic fixture"}
