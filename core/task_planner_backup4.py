class AstraPlanner:
    def __init__(self, brain, tasks, memory):
        self.brain = brain
        self.tasks = tasks
        self.memory = memory

    def create_plan(self, objective):
        memories = self.memory.recall()
        memory_context = "\n".join(str(row) for row in memories)

        prompt = f"""
You are ASTRA, a careful AI task planner.

Saved memories:
{memory_context}

Objective:
{objective}

RULES:
- Do not assume a GitHub repository exists.
- Do not invent project paths, URLs, tools or access.
- Check whether essential information is available.
- If the repository location is unknown, ask:
  "Where is the TestGame project located?"
- If required information is missing, STOP planning and ask one question.
- Do not create execution steps until essential details are confirmed.
- Separate known facts from unknown information.
- Never claim actions were performed.

Return a short, clear response in the user's language.
"""

        response = self.brain.think(prompt)
        self.tasks.add(objective)
        return response
