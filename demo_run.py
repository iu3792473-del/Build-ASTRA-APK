from core.astra_advanced_hypothesis_engine import AdvancedHypothesisEngine
from core.astra_safe_poc_engine import SafeLocalPoCRunner
from core.astra_advanced_verification_engine import VerificationEngine
from core.astra_advanced_report_generator import ReportGenerator

def main():
    objective = "Assess consistency of a fictional game's inventory and transaction state."
    observations = {
        "game": "SyntheticDemoGame",
        "systems": ["inventory", "trading", "missions"],
        "note": "All values below are invented local test data."
    }
    hypotheses = AdvancedHypothesisEngine().generate(objective, observations)["hypotheses"]
    runner = SafeLocalPoCRunner()

    # Intentional synthetic inconsistency to demonstrate detection.
    first = runner.run("inventory_balance_consistency",
                       {"inventory_value": 120, "ledger_value": 100})
    repeat = runner.run("inventory_balance_consistency",
                        {"inventory_value": 120, "ledger_value": 100})
    verification = VerificationEngine().verify(first, repeat)

    report = ReportGenerator().write(
        "bug_research", objective, hypotheses, [first], verification)
    print("ASTRA ADVANCED RESEARCH: COMPLETE")
    print("Hypotheses:", len(hypotheses))
    print("Local simulation:", verification["status"])
    print("Report:", report)
    print("NOTE: Synthetic demo only; no live game or server was contacted.")

if __name__ == "__main__":
    main()
