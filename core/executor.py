from pathlib import Path

class AstraExecutor:
    def __init__(self, tasks):
        self.tasks = tasks
        self.logs = Path.home() / "ASTRA" / "logs"
        self.logs.mkdir(parents=True, exist_ok=True)

    def execute(self, task_id):
        task = next(
            (r for r in self.tasks.list_tasks() if r[0] == task_id),
            None
        )

        if task is None:
            return {"status": "error", "message": "Task not found."}

        if task[2] == "completed":
            return {"status": "error", "message": "Task already completed."}

        if task[2] != "approved":
            return {"status": "error", "message": "Task requires approval."}

        self.tasks.update_status(task_id, "in_progress")
        file_path = self.logs / f"task_{task_id}_test.txt"

        try:
            if file_path.exists():
                raise FileExistsError("Execution file already exists.")

            file_path.write_text(
                f"ASTRA test action completed for task {task_id}.",
                encoding="utf-8"
            )

            if not file_path.is_file():
                raise OSError("File verification failed.")

            self.tasks.update_status(task_id, "completed")

            return {
                "status": "completed",
                "task_id": task_id,
                "file": str(file_path),
                "message": "Action completed and verified."
            }

        except Exception as error:
            self.tasks.update_status(task_id, "failed")
            return {
                "status": "error",
                "message": str(error)
            }

    def verify(self, result):
        if result.get("status") != "completed":
            return "Task is not completed."

        path = Path(result["file"])

        if path.parent != self.logs or not path.is_file():
            return "File verification failed."

        return "Task completed. File verified."
