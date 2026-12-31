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

        rules = (
            "You are an exploratory game QA analyst. "
            "Only analyze authorized test environments. "
            "Never suggest live currency manipulation, cheating, "
            "anti-cheat bypass or unauthorized access. "
            "Separate assumptions from evidence. Never invent bugs."
        )

        tasks = [
            "PASS 1: Model game systems, entities, state transitions, "
            "dependencies and invariants. Generate distinct bug hypotheses.",

            "PASS 2: Independently explore boundary conditions, interrupted "
            "operations, repeated actions, unexpected ordering, stale state "
            "and cross-system interactions. Avoid duplicate hypotheses.",

            "PASS 3: Critically challenge every hypothesis. Give expected "
            "invariant, supporting observation, disproof condition and "
            "safe reproducibility criteria."
        ]

        rounds = []
        for i, task in enumerate(tasks):
            previous = "\n".join(rounds)[-2500:] if rounds else "None"
            prompt = (
                rules + "\nOBJECTIVE: " + objective +
                "\n" + task +
                "\nPrevious findings:\n" + previous +
                "\nReturn concrete numbered analysis. Do not repeat instructions."
            )
            try:
                result = str(self.brain.think(prompt, max_tokens=320)).strip()
                if not result or result.startswith("Brain Error:") or result.startswith("Model Error:"):
                    return {"status": "error", "message": result or "Empty model output"}
                rounds.append(result[:4500])
            except Exception as exc:
                return {"status": "error", "message": str(exc)}

        record = {
            "objective": objective,
            "created": datetime.now().isoformat(),
            "status": "unverified_candidates",
            "passes": rounds
        }

        path = self.base / (datetime.now().strftime("%Y%m%d_%H%M%S_%f") + ".json")
        path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")

        return {
            "status": "completed",
            "passes": len(rounds),
            "report": str(path),
            "result": "\n\n".join(
                f"PASS {i+1}:\n{x}" for i, x in enumerate(rounds)
            )
        }
