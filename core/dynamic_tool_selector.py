import re


class AstraDynamicToolSelector:

    STOPWORDS = {
        "the", "a", "an", "is", "are", "to", "for",
        "and", "or", "of", "in", "on", "with",
        "please", "my", "me", "do", "this", "that"
    }

    def _tokens(self, text):
        words = re.findall(r"[a-zA-Z0-9_]+", str(text).lower())
        return {
            word for word in words
            if len(word) > 1 and word not in self.STOPWORDS
        }

    def select(self, objective, tools):

        if not isinstance(objective, str) or not objective.strip():
            return {
                "status": "error",
                "message": "A valid objective is required."
            }

        if not isinstance(tools, list):
            return {
                "status": "error",
                "message": "Tool list must be a list."
            }

        objective_tokens = self._tokens(objective)
        candidates = []

        for tool in tools:

            if not isinstance(tool, dict):
                continue

            if not tool.get("enabled", False):
                continue

            name = tool.get("name", "")
            description = tool.get("description", "")

            if not isinstance(name, str):
                continue

            searchable = self._tokens(
                name + " " + str(description)
            )

            matches = objective_tokens.intersection(searchable)
            score = len(matches)

            if name.lower() in objective.lower():
                score += 3

            if score > 0:
                candidates.append({
                    "name": name,
                    "score": score,
                    "matched_terms": sorted(matches),
                    "requires_approval": tool.get(
                        "requires_approval", True
                    )
                })

        candidates.sort(
            key=lambda item: (-item["score"], item["name"])
        )

        if not candidates:
            return {
                "status": "no_match",
                "message": "No suitable enabled tool found.",
                "candidates": []
            }

        best = candidates[0]

        return {
            "status": "selected",
            "selected_tool": best["name"],
            "score": best["score"],
            "requires_approval": best["requires_approval"],
            "candidates": candidates
        }
