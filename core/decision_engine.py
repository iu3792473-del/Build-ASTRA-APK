class AstraDecisionEngine:

    def evaluate(self, options, criteria=None):
        criteria = criteria or {
            "effectiveness": 0.40,
            "safety": 0.35,
            "simplicity": 0.25
        }

        results = []

        for option in options:
            scores = option.get("scores", {})

            total = sum(
                scores.get(key, 0) * weight
                for key, weight in criteria.items()
            )

            results.append({
                "name": option.get("name", "Unnamed"),
                "score": round(total, 2),
                "reason": option.get("reason", "")
            })

        results.sort(
            key=lambda item: item["score"],
            reverse=True
        )

        return {
            "recommended": results[0] if results else None,
            "alternatives": results[1:],
            "total_options": len(results)
        }

    def format_result(self, result):
        lines = ["ASTRA DECISION REPORT"]

        if not result["recommended"]:
            return "No options available."

        best = result["recommended"]

        lines.extend([
            "",
            f"Recommended: {best['name']}",
            f"Score: {best['score']}",
            f"Reason: {best['reason']}",
            "",
            "Alternatives:"
        ])

        for item in result["alternatives"]:
            lines.append(
                f"- {item['name']} ({item['score']})"
            )

        return "\n".join(lines)
