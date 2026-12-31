class AstraContextIntelligence:

    def __init__(self, memory):
        self.memory = memory

    def retrieve(self, objective, limit=10):
        memories = self.memory.recall(limit=100)

        if not memories:
            return {
                "facts": [],
                "context": "No saved memories found."
            }

        keywords = set(
            word.lower().strip(".,?!")
            for word in objective.split()
            if len(word) > 2
        )

        scored = []

        for row in memories:
            content = str(row[1])
            text = content.lower()

            score = sum(
                1 for word in keywords
                if word in text
            )

            if score > 0:
                scored.append((score, content))

        scored.sort(key=lambda item: item[0], reverse=True)

        facts = [item[1] for item in scored[:limit]]

        return {
            "facts": facts,
            "context": "\n".join(facts) if facts
                       else "No directly relevant memories found."
        }

    def build_context(self, objective):
        result = self.retrieve(objective)

        return {
            "objective": objective,
            "relevant_facts": result["facts"],
            "memory_context": result["context"]
        }
