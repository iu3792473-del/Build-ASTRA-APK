import ast
import sys
from pathlib import Path

RULES = {
    "eval": ("HIGH", "Dynamic eval() execution"),
    "exec": ("HIGH", "Dynamic exec() execution"),
    "system": ("MEDIUM", "OS command execution"),
    "Popen": ("MEDIUM", "Subprocess execution"),
}

def audit(root):
    root = Path(root).resolve()

    if not root.is_dir():
        print("ERROR: Project directory not found.")
        return

    findings = []
    scanned = 0

    for path in root.rglob("*.py"):
        if any(x in path.parts for x in
               (".git", "__pycache__", "venv", ".venv")):
            continue

        try:
            if path.stat().st_size > 2_000_000:
                continue

            source = path.read_text(encoding="utf-8")
            tree = ast.parse(source)
            scanned += 1

            for node in ast.walk(tree):
                if isinstance(node, ast.Call):
                    name = ""

                    if isinstance(node.func, ast.Name):
                        name = node.func.id
                    elif isinstance(node.func, ast.Attribute):
                        name = node.func.attr

                    if name in RULES:
                        severity, issue = RULES[name]
                        findings.append(
                            (path, node.lineno, severity, issue)
                        )

                    if name == "run" and isinstance(node.func, ast.Attribute):
                        for keyword in node.keywords:
                            if keyword.arg == "shell" and isinstance(
                                keyword.value, ast.Constant
                            ) and keyword.value.value is True:
                                findings.append(
                                    (path, node.lineno, "HIGH",
                                     "subprocess.run uses shell=True")
                                )

        except SyntaxError as error:
            findings.append(
                (path, error.lineno or 0, "ERROR",
                 f"Python syntax error: {error.msg}")
            )
        except (OSError, UnicodeError) as error:
            print(f"SKIPPED: {path}: {error}")

    print("\n===== ASTRA CODE AUDIT =====")
    print("Project:", root)
    print("Python files scanned:", scanned)
    print("Findings:", len(findings))

    for path, line, severity, issue in findings:
        print(f"\n[{severity}] {path}:{line}")
        print("Issue:", issue)

    if not findings:
        print("\nNo matching issues found.")
    print("\nAudit completed. No files modified.")

if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("Usage: python tools/code_auditor.py PROJECT_PATH")
    else:
        audit(sys.argv[1])
