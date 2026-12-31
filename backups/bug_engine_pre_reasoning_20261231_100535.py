import json
from datetime import datetime
from pathlib import Path

class AstraAutonomousBugEngine:
    def __init__(self, brain):
        self.brain = brain
        self.base = Path.home() / "ASTRA" / "bug_research"
        self.base.mkdir(parents=True, exist_ok=True)

    def explore(self, objective):
        if not isinstance(objective, str) or not objective.strip():
            return {"status": "error", "message": "Objective required"}

        prompt = f"""
You are ASTRA Autonomous Bug Discovery Engine.
Analyze this game-testing objective: {objective}

Generate diverse, non-exploitative hypotheses about possible
logic flaws, edge cases, inconsistent state transitions,
validation gaps and unexpected interactions.

Only propose checks suitable for an owned or explicitly
authorized test environment. Never propose modifying live
accounts, currency, other players' data, bypassing anti-cheat,
or unauthorized server access.

Think independently across multiple directions.
Separate assumptions from observations.
Do not claim a bug is confirmed without reproducible evidence.

Return:
OBJECTIVE:
POSSIBLE BUG CANDIDATES:
1.
2.
3.
4.
5.
EDGE CASES:
SAFE VALIDATION IDEAS:
MISSING INFORMATION:
CONFIDENCE:
"""
        rounds = []
        for i in range(3):
            try:
                context = "\n".join(rounds[-1:])[-5000:]
                result = self.brain.think(
                    prompt + ("\nPrevious analysis:\n" + context if context else "")
                    + f"\nReasoning pass: {i+1}. Explore a different angle."
                )
                if not isinstance(result, str):
                    result = str(result)
                rounds.append(result[:7000])
            except Exception as exc:
                return {"status": "error", "message": str(exc)}

        record = {
            "objective": objective,
            "created": datetime.now().isoformat(),
            "status": "unverified_candidates",
            "passes": rounds
        }
        path = self.base / (
            datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".json"
        )
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False),
                        encoding="utf-8")
        return {
            "status": "completed",
            "passes": len(rounds),
            "report": str(path),
            "result": rounds[-1][:5000]
        }
