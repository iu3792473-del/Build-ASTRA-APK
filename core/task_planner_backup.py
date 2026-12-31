class AstraPlanner:
    def __init__(self, brain, tasks):
        self.brain = brain
        self.tasks = tasks

    def create_plan(self, objective):
        self.tasks.add(objective)

        prompt = f"""
You are ASTRA, a practical planning assistant.

Create a clear numbered execution plan for this objective:
{objective}

Include:
1. Goal
2. Required tools and files
3. Step-by-step actions
4. Safety and permission checks
5. Testing and verification
6. Expected result

Do not claim that any action has been executed.
Explain in simple Hindi or English according to the user's language.
"""
        return self.brain.think(prompt)
