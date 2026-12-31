try:
    from .task_understanding import AstraTaskUnderstanding
    from .complexity_analyzer import AstraComplexityAnalyzer
    from .reasoning_controller import AstraReasoningController
    from .intelligence_evaluator import AstraIntelligenceEvaluator
    from .intelligence_orchestrator import AstraIntelligenceOrchestrator
    from .knowledge_engine import AstraKnowledgeEngine
    from .dynamic_reasoning import AstraDynamicReasoning
except ImportError:
    from task_understanding import AstraTaskUnderstanding
    from complexity_analyzer import AstraComplexityAnalyzer
    from reasoning_controller import AstraReasoningController
    from intelligence_evaluator import AstraIntelligenceEvaluator
    from intelligence_orchestrator import AstraIntelligenceOrchestrator
    from knowledge_engine import AstraKnowledgeEngine
    from dynamic_reasoning import AstraDynamicReasoning


class AstraCoreIntelligence:

    def __init__(self, brain, tasks, memory, orchestrator=None):
        self.brain = brain
        self.tasks = tasks
        self.memory = memory
        self.orchestrator = (
            orchestrator or
            AstraIntelligenceOrchestrator(brain, tasks, memory)
        )
        self.understanding = AstraTaskUnderstanding()
        self.complexity = AstraComplexityAnalyzer()
        self.reasoning = AstraReasoningController()
        self.dynamic_reasoning = AstraDynamicReasoning()
        self.knowledge = AstraKnowledgeEngine(memory)
        self.evaluator = AstraIntelligenceEvaluator()

    def analyze(self, objective):
        if not isinstance(objective, str) or not objective.strip():
            return {
                "status": "error",
                "message": "Objective cannot be empty."
            }

        try:
            base = self.orchestrator.analyze_objective(objective)

            if base.get("status") == "error":
                return base

            task_data = base.get("task_analysis", {})
            if not isinstance(task_data, dict):
                task_data = {}

            understood = self.understanding.analyze(
                objective,
                self.orchestrator.task_intelligence,
                base.get("context", {})
            )

            complexity = self.complexity.analyze(
                objective, task_data
            )

            strategy = self.reasoning.select_strategy(
                task_data.get("task_type", "general"),
                complexity
            )

            dynamic = self.dynamic_reasoning.analyze(
                objective,
                task_data,
                understood,
                complexity
            )

            reasoning = dict(base.get("reasoning", {}))
            reasoning["status"] = dynamic["status"]
            reasoning["recommended_action"] = (
                "Clarify missing requirements."
                if dynamic["status"] == "needs_clarification"
                else "Proceed with the proposed reasoning steps."
            )
            reasoning["steps"] = dynamic["decomposition"]["steps"]

            result = {
                "status": dynamic["status"],
                "objective": objective.strip(),
                "task_understanding": understood,
                "complexity": complexity,
                "reasoning_strategy": strategy,
                "dynamic_reasoning": dynamic,
                "context": base.get("context", {}),
                "knowledge_context": self.knowledge.retrieve(objective),
                "reasoning": reasoning,
                "task_analysis": task_data
            }

            result["evaluation"] = self.evaluator.evaluate(result)

            if understood.get("needs_clarification"):
                result["status"] = "needs_clarification"

            return result

        except Exception as exc:
            return {
                "status": "error",
                "message": str(exc)
            }
