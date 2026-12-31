from datetime import datetime

try:
    from .task_intelligence import AstraTaskIntelligence
    from .context_intelligence import AstraContextIntelligence
    from .reasoning_engine import AstraReasoningEngine
    from .decision_engine import AstraDecisionEngine
except ImportError:
    from task_intelligence import AstraTaskIntelligence
    from context_intelligence import AstraContextIntelligence
    from reasoning_engine import AstraReasoningEngine
    from decision_engine import AstraDecisionEngine


class AstraIntelligenceOrchestrator:

    def __init__(self, brain, tasks, memory):
        self.brain = brain
        self.tasks = tasks
        self.memory = memory

        self.task_intelligence = AstraTaskIntelligence()
        self.context_intelligence = AstraContextIntelligence(memory)
        self.reasoning_engine = AstraReasoningEngine()
        self.decision_engine = AstraDecisionEngine()

    def analyze_objective(self, objective):

        objective = objective.strip()

        if not objective:
            return {
                "status": "error",
                "message": "Objective cannot be empty."
            }

        context = self.context_intelligence.build_context(
            objective
        )

        task_analysis = self.task_intelligence.analyze(
            objective,
            context
        )

        reasoning = self.reasoning_engine.analyze(
            objective,
            context,
            task_analysis
        )

        return {
            "status": "needs_clarification"
            if task_analysis["needs_clarification"]
            else "analyzed",
            "objective": objective,
            "context": context,
            "task_analysis": task_analysis,
            "reasoning": reasoning
        }

    def select_strategy(self, task_type):

        strategies = {
            "code_audit": [
                {
                    "name": "Static Analysis First",
                    "scores": {
                        "effectiveness": 9,
                        "safety": 10,
                        "simplicity": 8
                    },
                    "reason": "Read-only inspection before testing."
                },
                {
                    "name": "Manual Review First",
                    "scores": {
                        "effectiveness": 7,
                        "safety": 10,
                        "simplicity": 6
                    },
                    "reason": "Manual source review."
                }
            ],
            "code_change": [
                {
                    "name": "Analyze, Backup, Modify, Verify",
                    "scores": {
                        "effectiveness": 9,
                        "safety": 10,
                        "simplicity": 8
                    },
                    "reason": "Preserves existing files and verifies changes."
                }
            ],
            "research": [
                {
                    "name": "Collect and Cross-Verify",
                    "scores": {
                        "effectiveness": 9,
                        "safety": 10,
                        "simplicity": 8
                    },
                    "reason": "Cross-checks information before reporting."
                }
            ],
            "general": [
                {
                    "name": "Plan and Verify",
                    "scores": {
                        "effectiveness": 8,
                        "safety": 10,
                        "simplicity": 9
                    },
                    "reason": "Breaks the objective into verifiable steps."
                }
            ],
            "file_operation": [
                {
                    "name": "Inspect, Approve, Execute, Verify",
                    "scores": {
                        "effectiveness": 9,
                        "safety": 10,
                        "simplicity": 8
                    },
                    "reason": "Requires approval before file changes."
                }
            ]
        }

        options = strategies.get(
            task_type,
            strategies["general"]
        )

        decision = self.decision_engine.evaluate(options)

        return decision

    def create_plan(self, objective):

        result = self.analyze_objective(objective)

        if result["status"] == "error":
            return result["message"]

        task_analysis = result["task_analysis"]

        if result["status"] == "needs_clarification":
            return task_analysis["question"]

        decision = self.select_strategy(
            task_analysis["task_type"]
        )

        reasoning_report = self.reasoning_engine.format_analysis(
            result["reasoning"]
        )

        decision_report = self.decision_engine.format_result(
            decision
        )

        prompt = f"""
You are ASTRA, an advanced research and task-planning agent.

OBJECTIVE:
{result['objective']}

CURRENT DATE:
{datetime.now().strftime("%Y-%m-%d")}

RELEVANT MEMORY:
{result['context']['memory_context']}

TASK ANALYSIS:
{self.task_intelligence.format_plan(task_analysis)}

REASONING:
{reasoning_report}

STRATEGY DECISION:
{decision_report}

INSTRUCTIONS:

1. Understand the actual objective.
2. Use relevant memory without treating assumptions as facts.
3. Improve the proposed plan where necessary.
4. Identify dependencies and missing information.
5. Separate confirmed facts from hypotheses.
6. Give measurable verification criteria for each major step.
7. For security research, require an authorized target and scope.
8. Never claim an action was executed unless verified.
9. Do not execute or modify anything during planning.
10. Respond in the user's language.

Return a structured and practical research plan.
"""

        response = self.brain.think(prompt)

        task_id = self.tasks.add(objective)

        return (
            response
            + f"\n\nOrchestrator Status: Plan generated"
            + f"\nTask ID: {task_id}"
            + f"\nSelected Strategy: "
            + decision["recommended"]["name"]
        )
