
try:
    from .brain import AstraBrain
    from .memory_store import AstraMemory
    from .task_manager import AstraTasks
    from .executor import AstraExecutor
    from .task_planner import AstraPlanner
    from .tool_registry import AstraToolRegistry
    from .dynamic_tool_selector import AstraDynamicToolSelector
    from .multi_tool_planner import AstraMultiToolPlanner
    from .research_engine import AstraResearchEngine
    from .hypothesis_engine import AstraHypothesisEngine
    from .self_correction_engine import AstraSelfCorrectionEngine
    from .automated_testing_engine import AstraAutomatedTestingEngine
    from .verification_engine import AstraVerificationEngine
    from .core_intelligence import AstraCoreIntelligence
    from .knowledge_engine import AstraKnowledgeEngine
except ImportError:
    from brain import AstraBrain
    from memory_store import AstraMemory
    from task_manager import AstraTasks
    from executor import AstraExecutor
    from task_planner import AstraPlanner
    from tool_registry import AstraToolRegistry
    from dynamic_tool_selector import AstraDynamicToolSelector
    from multi_tool_planner import AstraMultiToolPlanner
    from research_engine import AstraResearchEngine
    from hypothesis_engine import AstraHypothesisEngine
    from self_correction_engine import AstraSelfCorrectionEngine
    from automated_testing_engine import AstraAutomatedTestingEngine
    from verification_engine import AstraVerificationEngine
    from core_intelligence import AstraCoreIntelligence
    from knowledge_engine import AstraKnowledgeEngine


class ASTRA:

    def __init__(self):
        print("Initializing ASTRA...")

        self.brain = AstraBrain()
        self.memory = AstraMemory()
        self.tasks = AstraTasks()
        self.planner = AstraPlanner(
            self.brain, self.tasks, self.memory
        )
        self.executor = AstraExecutor(self.tasks)

        self.registry = AstraToolRegistry()
        self.tool_selector = AstraDynamicToolSelector()
        self.multi_tool_planner = AstraMultiToolPlanner(self.tool_selector)
        self.research = AstraResearchEngine()
        self.hypotheses = AstraHypothesisEngine()
        self.self_correction = AstraSelfCorrectionEngine()
        self.testing = AstraAutomatedTestingEngine()
        self.verification = AstraVerificationEngine()
        self.last_result = None

        self.intelligence = AstraCoreIntelligence(
            self.brain,
            self.tasks,
            self.memory,
            getattr(self.planner, "orchestrator", None)
        )


        self.knowledge = AstraKnowledgeEngine(self.memory)

        try:
            from .autonomous_bug_engine import AstraAutonomousBugEngine
        except ImportError:
            from autonomous_bug_engine import AstraAutonomousBugEngine
        self.bug_engine = AstraAutonomousBugEngine(self.brain)

        self.register_tools()

        print("ASTRA is ready.")

    def register_tools(self):
        self.registry.register(
            "demo",
            "Harmless test tool",
            lambda args: "ASTRA Tool Registry is working."
        )

        def run_code_audit(args):
            from pathlib import Path
            from io import StringIO
            from contextlib import redirect_stdout
            from tools.code_auditor import audit

            project_path = args.get("project_path")

            if not isinstance(project_path, str) or not project_path.strip():
                return {"status": "error", "message": "project_path required"}

            root = Path(project_path).expanduser()

            if not root.is_dir():
                return {"status": "error", "message": "Project directory not found"}

            output = StringIO()

            with redirect_stdout(output):
                audit(root)

            return {
                "status": "completed",
                "project_path": str(root.resolve()),
                "audit_output": output.getvalue(),
                "read_only": True
            }

        self.registry.register(
            "code_audit",
            "Read-only Python security audit of an authorized project directory",
            run_code_audit,
            requires_approval=True
        )

        self.registry.register(
            "research_create",
            "Create a structured research record",
            lambda args: self.research.create_research(
                args.get("objective", "")
            ),
            requires_approval=False
        )

        self.registry.register(
            "research_report",
            "Generate a report from an existing research record",
            lambda args: self.research.report(
                args.get("research_id", "")
            ),
            requires_approval=False
        )

        self.registry.register(
            "research_question",
            "Add a question to a research project",
            lambda args: self.research.add_question(
                args.get("research_id", ""),
                args.get("question", "")
            ),
            requires_approval=False
        )

        self.registry.register(
            "research_hypothesis",
            "Add a hypothesis to a research project",
            lambda args: self.research.add_hypothesis(
                args.get("research_id", ""),
                args.get("hypothesis", "")
            ),
            requires_approval=False
        )

        self.registry.register(
            "research_finding",
            "Record an unverified research finding with evidence",
            lambda args: self.research.add_finding(
                args.get("research_id", ""),
                args.get("finding", ""),
                args.get("evidence", []),
                status="unverified"
            ),
            requires_approval=False
        )

        self.registry.register(
            "hypothesis_create",
            "Create a research hypothesis",
            lambda args: self.hypotheses.create(
                args.get("research_id", ""),
                args.get("hypothesis", ""),
                args.get("criteria")
            ),
            requires_approval=False
        )
        self.registry.register(
            "hypothesis_update",
            "Update hypothesis status and evidence",
            lambda args: self.hypotheses.update_status(
                args.get("hypothesis_id", ""),
                args.get("status", "untested")
            ),
            requires_approval=False
        )
        self.registry.register(
            "hypothesis_list",
            "List hypotheses for a research project",
            lambda args: self.hypotheses.list_hypotheses(**args),
            requires_approval=False
        )
        self.registry.register(
            "research_load",
            "Load an existing research record",
            lambda args: self.research.load(args.get("research_id")),
            requires_approval=False
        )
        self.registry.register(
            "research_source",
            "Add a source to a research project",
            lambda args: self.research.add_source(
                args.get("research_id", ""),
                args.get("source", ""),
                args.get("description", "")
            ),
            requires_approval=False
        )

        self.registry.register(
            "verify_finding",
            "Check research finding evidence and return verification status",
            lambda args: self.verification.verify_finding(
                args.get("finding", ""),
                args.get("evidence", [])
            ),
            requires_approval=False
        )

        self.registry.register(
            "verify_test",
            "Compare expected and actual test results",
            lambda args: self.verification.evaluate_test(
                args.get("expected"),
                args.get("actual")
            ),
            requires_approval=False
        )

        self.registry.register(
            "verify_task",
            "Independently check a task execution result",
            lambda args: self.verification.verify_task_result(
                args.get("result", {})
            ),
            requires_approval=False
        )


        self.registry.register(
            "test_create",
            "Create an automated research test",
            lambda args: self.testing.create_test(
                args.get("name"), args.get("expected"), args.get("actual")
            ),
            requires_approval=False
        )
        self.registry.register(
            "test_run",
            "Run a test and compare its actual result",
            lambda args: self.testing.run_test(
                args.get("test_id"), args.get("actual")
            ),
            requires_approval=False
        )
        self.registry.register(
            "test_report",
            "Generate automated testing results report",
            lambda args: self.testing.report(),
            requires_approval=False
        )

    def handle(self, message):
        text = message.strip()
        lower = text.lower()

        if lower.startswith("intelligence "):
            objective = text[len("intelligence "):].strip()
            return str(self.intelligence.analyze(objective))

        if lower.startswith("knowledge search "):
            query = text[len("knowledge search "):].strip()
            return str(self.knowledge.retrieve(query))

        if lower.startswith("knowledge remember "):
            value = text[len("knowledge remember "):].strip()
            parts = value.split("|", 1)
            if len(parts) != 2:
                return "Use: knowledge remember <concept> | <description>"
            return str(self.knowledge.remember(parts[0].strip(), parts[1].strip()))

        if lower.startswith("knowledge link "):
            parts = text[len("knowledge link "):].split("|")
            if len(parts) != 3:
                return "Use: knowledge link <source> | <relation> | <target>"
            return str(self.knowledge.link(*(p.strip() for p in parts)))

        if lower.startswith("knowledge experience "):
            parts = text[len("knowledge experience "):].split("|", 1)
            if len(parts) != 2:
                return "Use: knowledge experience <task> | <outcome>"
            return str(self.knowledge.record_experience(
                parts[0].strip(), parts[1].strip()
            ))


        if lower.startswith("select tool "):
            objective = text[len("select tool "):].strip()

            if not objective:
                return "Use: select tool <objective>"

            result = self.tool_selector.select(
                objective, self.registry.list_tools()
            )
            return str(result)

        if lower.startswith("plan tools "):
            objective = text[len("plan tools "):].strip()

            if not objective:
                return "Use: plan tools <objective>"

            result = self.multi_tool_planner.create_plan(
                objective, self.registry.list_tools()
            )
            self.last_tool_plan = result
            return str(result)

        if lower == "run plan":
            plan = getattr(self, "last_tool_plan", None)

            if not plan:
                return "No saved plan. Use: plan tools <objective>"

            result = self.registry.execute_plan(plan)
            return str(result)

        if lower.startswith("run workflow "):
            import json

            try:
                data = json.loads(text[len("run workflow "):])
                if not isinstance(data, dict):
                    raise ValueError("Workflow input must be a JSON object.")

                objective = data.get("objective")
                if not isinstance(objective, str) or not objective.strip():
                    raise ValueError("A research objective is required.")

                research = self.research.create_research(objective)
                research_id = research.get("id") if isinstance(research, dict) else None

                if not research_id:
                    raise ValueError("Research ID was not returned.")

                results = [{
                    "stage": "research_create",
                    "status": "success",
                    "research_id": research_id
                }]

                test_data = data.get("test")
                if isinstance(test_data, dict):
                    test = self.testing.create_test(
                        test_data.get("name"),
                        test_data.get("expected"),
                        test_data.get("actual")
                    )
                    test_id = test.get("id") if isinstance(test, dict) else None

                    if test_id and test_data.get("actual") is not None:
                        test_result = self.testing.run_test(
                            test_id, test_data.get("actual")
                        )
                        results.append({
                            "stage": "test_run",
                            "result": test_result
                        })
                    else:
                        results.append({
                            "stage": "test_create",
                            "result": test,
                            "note": "Test remains pending until actual result is supplied."
                        })

                finding_data = data.get("finding")
                if isinstance(finding_data, dict):
                    finding = finding_data.get("finding")
                    evidence = finding_data.get("evidence")

                    if finding and evidence:
                        verification = self.verification.verify_finding(
                            finding, evidence
                        )
                        self.research.add_finding(
                            research_id, finding, evidence,
                            status="unverified"
                        )
                        results.append({
                            "stage": "verify_finding",
                            "result": verification,
                            "note": "Independent verification is still required."
                        })
                    else:
                        results.append({
                            "stage": "verify_finding",
                            "status": "skipped",
                            "reason": "Finding and evidence are required."
                        })

                report = self.research.report(research_id)
                results.append({
                    "stage": "research_report",
                    "result": report
                })

                return str({
                    "status": "completed",
                    "research_id": research_id,
                    "results": results
                })

            except Exception as error:
                return str({
                    "status": "error",
                    "message": str(error)
                })

        if lower == "tools":
            tools = self.registry.list_tools()
            if not tools:
                return "No tools registered."

            return "\n".join(
                f"{t['name']} - {t['description']} "
                f"[Approval: {t['requires_approval']}]"
                for t in tools
            )

        if lower.startswith("tool "):
            name = text[5:].strip()
            if not name:
                return "Use tool <name>."

            result = self.registry.execute(name)

            if result["status"] == "approval_required":
                return f"Approval required. Type: confirm {name}"

            return str(result)

        if lower.startswith("confirm "):
            name = text[8:].strip()
            if not name:
                return "Use confirm <name>."

            result = self.registry.execute(
                name, approved=True
            )
            return str(result)

        if lower.startswith("remember "):
            content = text[9:].strip()
            if not content:
                return "What should I remember?"
            return self.memory.remember(content)

        if lower == "memories":
            rows = self.memory.recall()
            if not rows:
                return "No memories saved yet."

            return "\n".join(
                f"{row[0]}. {row[1]}" for row in rows
            )

        if lower.startswith("task "):
            title = text[5:].strip()
            if not title:
                return "Please provide a task."

            task_id = self.tasks.add(title)
            return f"Task #{task_id} added."

        if lower == "tasks":
            rows = self.tasks.list_tasks()
            if not rows:
                return "No tasks found."

            return "\n".join(
                f"#{r[0]} [{r[2]}] {r[1]}"
                for r in rows
            )

        if lower.startswith("execute "):
            title = text[8:].strip()
            if not title:
                return "Please provide a task title."

            task_id = self.tasks.add(title)
            return (
                "Task created. Execution not performed. "
                f"Task ID: {task_id}"
            )

        if lower.startswith("run "):
            parts = text.split(maxsplit=1)
            if len(parts) != 2 or not parts[1].isdigit():
                return "Use run <task_id>."

            self.last_result = self.executor.execute(
                int(parts[1])
            )
            return self.last_result["message"]

        if lower == "verify":
            if self.last_result is None:
                return "No recent executor result to verify."

            result = self.verification.verify_task_result(
                self.last_result
            )
            return (
                f"Verification: {result['status'].upper()}\n"
                f"Reason: {result['reason']}"
            )

        if lower.startswith("approve ") or lower.startswith("reject "):
            parts = text.split(maxsplit=1)
            if len(parts) != 2 or not parts[1].isdigit():
                return "Use approve <task_id> or reject <task_id>."

            task_id = int(parts[1])
            task = next(
                (r for r in self.tasks.list_tasks() if r[0] == task_id),
                None
            )

            if task is None:
                return "Task not found."

            if task[2] != "pending":
                return "Only pending tasks can be approved or rejected."

            status = (
                "approved"
                if lower.startswith("approve ")
                else "rejected"
            )
            self.tasks.update_status(task_id, status)

            return f"Task #{task_id} {status}. No action executed."


        if lower.startswith("test create "):
            payload = text[len("test create "):]
            parts = payload.split("|", 1)
            if len(parts) != 2:
                return "Use test create <name> | <expected>"
            name, expected = map(str.strip, parts)
            return str(self.testing.create_test(name, expected))

        if lower.startswith("test run "):
            payload = text[len("test run "):]
            parts = payload.split("|", 1)
            if len(parts) != 2:
                return "Use test run <test_id> | <actual>"
            test_id, actual = map(str.strip, parts)
            return str(self.testing.run_test(test_id, actual))

        if lower == "test report":
            return str(self.testing.report())

        if lower.startswith("diagnose "):
            error = text[len("diagnose "):].strip()
            analysis = self.self_correction.analyze_error(error)
            return str(analysis)

        if lower.startswith("recovery plan "):
            error = text[len("recovery plan "):].strip()
            analysis = self.self_correction.analyze_error(error)
            return str(self.self_correction.create_recovery_plan(analysis))

        if lower == "correction report":
            return str(self.self_correction.report())

        if lower.startswith("hypothesis create "):
            payload = text[len("hypothesis create "):]
            if "|" not in payload:
                return "Use hypothesis create <research_id> | <hypothesis>"
            research_id, hypothesis = map(str.strip, payload.split("|", 1))
            return str(self.hypotheses.create(research_id, hypothesis))

        if lower.startswith("hypothesis list "):
            research_id = text[len("hypothesis list "):].strip()
            records = self.hypotheses.list_hypotheses(research_id)
            if not records:
                return "No hypotheses found."
            return "\n".join(
                f"{r['id']} [{r['status']}] {r['hypothesis']}"
                for r in records
            )

        if lower.startswith("hypothesis evidence "):
            payload = text[len("hypothesis evidence "):]
            if "|" not in payload:
                return "Use hypothesis evidence <id> | <evidence>"
            hypothesis_id, evidence = map(str.strip, payload.split("|", 1))
            return str(self.hypotheses.add_evidence(hypothesis_id, evidence))

        if lower.startswith("hypothesis status "):
            payload = text[len("hypothesis status "):]
            if "|" not in payload:
                return "Use hypothesis status <id> | <status>"
            hypothesis_id, status = map(str.strip, payload.split("|", 1))
            return str(self.hypotheses.update_status(hypothesis_id, status.lower()))

        if lower.startswith("web read "):
            try:
                from .web_research_engine import AstraWebResearch
            except ImportError:
                from web_research_engine import AstraWebResearch
            parts = text[len("web read "):].strip().split("|", 1)
            if len(parts) != 2:
                return "Use: web read <research_id> | <URL>"
            return AstraWebResearch(self.research).read(
                parts[0].strip(), parts[1].strip()
            )

        if lower.startswith("web search "):
            from .web_research_engine import AstraWebResearch
            parts = text[len("web search "):].split("|", 1)
            if len(parts) != 2:
                return "Use: web search <research_id> | <query>"
            return AstraWebResearch(self.research).search(
                parts[0].strip(), parts[1].strip(), 5
            )

        if lower.startswith("research create "):
            objective = text[len("research create "):].strip()
            result = self.research.create_research(objective)
            if result["status"] == "error":
                return result["message"]
            return f"Research created. ID: {result['id']}"

        if lower.startswith("research report "):
            research_id = text[len("research report "):].strip()
            return self.research.report(research_id)

        if lower.startswith("research question "):
            payload = text[len("research question "):]
            if "|" not in payload:
                return "Use research question <id> | <question>"
            research_id, question = map(str.strip, payload.split("|", 1))
            return str(self.research.add_question(research_id, question))

        if lower.startswith("research hypothesis "):
            payload = text[len("research hypothesis "):]
            if "|" not in payload:
                return "Use research hypothesis <id> | <hypothesis>"
            research_id, hypothesis = map(str.strip, payload.split("|", 1))
            return str(self.research.add_hypothesis(research_id, hypothesis))

        if lower.startswith("research finding "):
            payload = text[len("research finding "):]
            if "|" not in payload:
                return "Use research finding <id> | <finding>"
            research_id, finding = map(str.strip, payload.split("|", 1))
            return str(self.research.add_finding(research_id, finding))


        if lower.startswith("research source "):
            payload = text[len("research source "):]
            parts = [x.strip() for x in payload.split("|", 3)]
            if len(parts) < 2:
                return "Use research source <id> | <source> | <description> | <type>"
            research_id, source_name = parts[:2]
            description = parts[2] if len(parts) > 2 else ""
            source_type = parts[3] if len(parts) > 3 else "unspecified"
            return str(self.research.add_source(
                research_id, source_name, description, source_type
            ))

        if lower.startswith("research evidence "):
            payload = text[len("research evidence "):]
            parts = [x.strip() for x in payload.split("|", 3)]
            if len(parts) != 4:
                return "Usage: research evidence <id> | <finding_id> | <source_id> | <details>"
            research_id, finding_id, source_id, details = parts
            try:
                return str(self.research.add_evidence(research_id, int(finding_id), int(source_id), details))
            except ValueError:
                return "Finding ID and source ID must be integers."

        if lower.startswith("research evaluate "):
            payload = text[len("research evaluate "):]
            parts = [x.strip() for x in payload.split("|")]
            if len(parts) != 2:
                return "Use research evaluate <id> | <finding_id>"
            return str(self.research.evaluate_finding(
                parts[0], int(parts[1])
            ))

        if lower.startswith("research hypothesis evaluate "):
            payload = text[len("research hypothesis evaluate "):]
            parts = [x.strip() for x in payload.split("|")]
            if len(parts) != 2:
                return "Use research hypothesis evaluate <id> | <hypothesis_id>"
            return str(self.research.evaluate_hypothesis(
                parts[0], int(parts[1])
            ))

        if lower.startswith("research progress "):
            research_id = text[len("research progress "):].strip()
            return str(self.research.progress(research_id))

        if lower.startswith("safe propose "):
            import json
            try:
                from core.safe_execution import AstraSafeExecution
            except ImportError:
                from safe_execution import AstraSafeExecution
            payload = text[len("safe propose "):]
            parts = payload.split("|", 1)
            if len(parts) != 2:
                return 'Usage: safe propose <registered_tool> | {"argument": "value"}'
            tool_name = parts[0].strip()
            try:
                arguments = json.loads(parts[1].strip())
            except json.JSONDecodeError as exc:
                return f"Invalid JSON arguments: {exc}"
            controller = getattr(self, "_safe_execution", None)
            if controller is None:
                controller = AstraSafeExecution(self.registry)
                self._safe_execution = controller
            return str(controller.propose(tool_name, arguments))

        if lower.startswith("safe approve "):
            try:
                from core.safe_execution import AstraSafeExecution
            except ImportError:
                from safe_execution import AstraSafeExecution
            token = text[len("safe approve "):].strip()
            controller = getattr(self, "_safe_execution", None)
            if controller is None:
                controller = AstraSafeExecution(self.registry)
                self._safe_execution = controller
            return str(controller.approve(token))

        if lower.startswith("safe reject "):
            try:
                from core.safe_execution import AstraSafeExecution
            except ImportError:
                from safe_execution import AstraSafeExecution
            token = text[len("safe reject "):].strip()
            controller = getattr(self, "_safe_execution", None)
            if controller is None:
                controller = AstraSafeExecution(self.registry)
                self._safe_execution = controller
            return str(controller.reject(token))

        if lower.startswith("recovery "):
            try:
                from core.recovery_engine import AstraRecoveryEngine
            except ImportError:
                from recovery_engine import AstraRecoveryEngine
            error_text = text[len("recovery "):].strip()
            return str(AstraRecoveryEngine().analyze_error(error_text))


        if lower in ("system status", "system monitor"):
            try:
                from core.system_monitor import AstraSystemMonitor
            except ImportError:
                from system_monitor import AstraSystemMonitor
            return str(AstraSystemMonitor().status())

        if lower in ("system benchmark", "benchmark"):
            try:
                from core.benchmark_engine import AstraBenchmark
            except ImportError:
                from benchmark_engine import AstraBenchmark
            return str(AstraBenchmark().run())

        if lower in ("system capabilities", "capabilities"):
            try:
                from core.capability_detector import AstraCapabilityDetector
            except ImportError:
                from capability_detector import AstraCapabilityDetector
            return str(AstraCapabilityDetector().detect())

        if lower.startswith("plan "):
            objective = text[5:].strip()
            return self.planner.create_plan(objective)

        if lower == "help":
            return (
                "Commands:\n"
                "remember <text>\n"
                "memories\n"
                "task <title>\n"
                "tasks\n"
                "execute <title>\n"
                "run <task_id>\n"
                "verify\n"
                "approve <task_id>\n"
                "reject <task_id>\n"
                "plan <objective>\n"
                "tools\n"
                "tool <name>\n"
                "confirm <name>\n"
                "exit"
            )


        if lower.startswith("bug explore "):
            objective = text[len("bug explore "):].strip()
            result = self.bug_engine.explore(objective)
            if result.get("status") == "completed":
                return (
                    "BUG EXPLORATION COMPLETED | "
                    f"Passes: {result['passes']} | "
                    f"Report: {result['report']}\n"
                    f"{result['result']}"
                )
            return result

        return self.brain.think(text)


def main():
    astra = ASTRA()

    while True:
        try:
            message = input("\nYou: ").strip()

            if message.lower() == "exit":
                print("ASTRA: Session ended.")
                break

            if not message:
                continue

            print("\nASTRA:", astra.handle(message))

        except KeyboardInterrupt:
            print("\nASTRA: Session interrupted.")
            break

        except Exception as error:
            print("ASTRA Error:", error)


if __name__ == "__main__":
    main()

