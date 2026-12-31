try:
    from .task_intelligence import AstraTaskIntelligence
    from .context_intelligence import AstraContextIntelligence
    from .reasoning_engine import AstraReasoningEngine
except ImportError:
    from task_intelligence import AstraTaskIntelligence
    from context_intelligence import AstraContextIntelligence
    from reasoning_engine import AstraReasoningEngine


class AstraPlanner:

    def __init__(self, brain, tasks, memory):
        self.brain = brain
        self.tasks = tasks
        self.memory = memory

        self.intelligence = AstraTaskIntelligence()
        self.context_intelligence = AstraContextIntelligence(memory)
        self.reasoning = AstraReasoningEngine()

    def create_plan(self, objective):

        context = self.context_intelligence.build_context(objective)

        analysis = self.intelligence.analyze(objective)

        reasoning_result = self.reasoning.analyze(
            objective,
            context,
            analysis
        )

        reasoning_report = self.reasoning.format_analysis(
            reasoning_result
        )

        if analysis["needs_clarification"]:
            return analysis["question"]

        task_plan = self.intelligence.format_plan(analysis)

        prompt = f"""
You are ASTRA, an intelligent AI task planner.

OBJECTIVE:
{objective}

RELEVANT MEMORIES:
{context['memory_context']}

TASK ANALYSIS:
{task_plan}

REASONING REPORT:
{reasoning_report}

RULES:
- Use relevant saved facts.
- Never invent paths, tools or permissions.
- Identify missing information.
- Ask one question if essential information is missing.
- Evaluate the proposed steps logically.
- Never claim execution has happened.
- Improve the plan when useful.
- Respond in the user's language.
"""

        response = self.brain.think(prompt)
        self.tasks.add(objective)

        return response
