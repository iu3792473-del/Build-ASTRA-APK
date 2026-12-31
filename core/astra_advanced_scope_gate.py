"""Strict scope gate: this kit only executes tests against local fixtures."""
from dataclasses import dataclass

@dataclass
class ScopeDecision:
    allowed: bool
    reason: str
    mode: str

class AdvancedScopeGate:
    SAFE_MODES = {"local_simulation", "offline_analysis"}

    def authorize(self, mode="offline_analysis", target="local_fixture",
                  action="analyze", network=False):
        if mode not in self.SAFE_MODES:
            return ScopeDecision(False, "Only offline analysis or local simulation is supported.", mode)
        if network:
            return ScopeDecision(False, "Network actions are disabled in this research kit.", mode)
        if target not in {"local_fixture", "user_supplied_observation", "local_source_code"}:
            return ScopeDecision(False, "Target is outside the supported local scope.", mode)
        if action in {"live_exploit", "currency_change", "account_change",
                      "auth_bypass", "server_intrusion", "remote_poc"}:
            return ScopeDecision(False, "State-changing or unauthorized live exploitation is not supported.", mode)
        return ScopeDecision(True, "Allowed within offline/local scope.", mode)

    def require(self, **kwargs):
        decision = self.authorize(**kwargs)
        if not decision.allowed:
            raise PermissionError(decision.reason)
        return decision
