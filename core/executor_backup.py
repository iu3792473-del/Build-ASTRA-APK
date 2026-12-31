class AstraExecutor:
    def __init__(self, tasks):
        self.tasks = tasks

    def execute(self, title):
        task_id = self.tasks.add(title)
        return {
            "status": "created",
            "task_id": task_id,
            "message": "Task created. Execution requires approval."
        }

    def verify(self, result):
        if result.get("status") == "created":
            return "Task successfully created. Not yet executed."
        return "Task status needs review."
