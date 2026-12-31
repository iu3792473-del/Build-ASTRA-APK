try:
    from .intelligence_orchestrator import AstraIntelligenceOrchestrator
except ImportError:
    from intelligence_orchestrator import AstraIntelligenceOrchestrator


class AstraPlanner:

    def __init__(self, brain, tasks, memory):
        self.brain = brain
        self.tasks = tasks
        self.memory = memory

        self.orchestrator = AstraIntelligenceOrchestrator(
            brain,
            tasks,
            memory
        )

    def create_plan(self, objective):
        return self.orchestrator.create_plan(objective)
