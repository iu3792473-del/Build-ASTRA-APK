try:
    from .task_intelligence import AstraTaskIntelligence
    from .context_intelligence import AstraContextIntelligence
except ImportError:
    from task_intelligence import AstraTaskIntelligence
    from context_intelligence import AstraContextIntelligence


class AstraPlanner:

    def __init__(self, brain, tasks, memory):
        self.brain = brain
        self.tasks = tasks
        self.memory = memory
        self.intelligence = AstraTaskIntelligence()
        self.context_intelligence = AstraContextIntelligence(memory)

    def create_plan(self, objective):

        context = self.context_intelligence.build_context(objective)
        analysis = self.intelligence.analyze(objective)

        if analysis["needs_clarification"]:
            return analysis["question"]

        task_plan = self.intelligence.format_plan(analysis)

        prompt = f"""
You are ASTRA, an intelligent task planner.

OBJECTIVE:
{objective}

RELEVANT SAVED FACTS:
{context['memory_context']}

TASK ANALYSIS:
{task_plan}

RULES:
- Use relevant saved facts.
- Never invent paths, tools or permissions.
- Identify missing information.
- Ask one question if essential information is missing.
- Never claim execution has happened.
- Improve the proposed plan when useful.
- Respond in the user's language.
- Keep the response clear and practical.
"""

        response = self.brain.think(prompt)
        self.tasks.add(objective)

        return response
