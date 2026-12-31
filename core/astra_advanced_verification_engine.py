"""Independent verification of local simulation candidates."""
class VerificationEngine:
    def verify(self, poc_result, repeat_result=None):
        checks = poc_result.get("checks", [])
        failed = [c for c in checks if not c.get("passed", False)]
        repeat_ok = True
        if repeat_result is not None:
            repeat_failed = [c for c in repeat_result.get("checks", [])
                             if not c.get("passed", False)]
            repeat_ok = bool(repeat_failed) == bool(failed)
        confirmed = bool(failed) and repeat_ok
        return {
            "status": "CONFIRMED_IN_LOCAL_SIMULATION" if confirmed else
                      ("NOT_REPRODUCED" if not failed else "UNVERIFIED"),
            "independent_repeat_consistent": repeat_ok,
            "failed_checks": failed,
            "limitations": "This verifies only the supplied synthetic fixture, not a live game."
        }
