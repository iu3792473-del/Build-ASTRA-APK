import subprocess
from config import (
    MODEL_PATH,
    LLAMA_CLI,
    CONTEXT_SIZE,
    MAX_TOKENS,
    SYSTEM_PROMPT
)

class AstraBrain:

    def __init__(self):
        self.history = []

    def think(self, user_message):
        self.history.append(
            f"User: {user_message}"
        )

        prompt = SYSTEM_PROMPT + "\n\n"

        prompt += "\n".join(
            self.history[-8:]
        )

        prompt += "\nASTRA:"

        command = [
            str(LLAMA_CLI),
            "-m", str(MODEL_PATH),
            "-c", str(CONTEXT_SIZE),
            "-t", "4",
            "-n", str(MAX_TOKENS),
            "--temp", "0.7",
            "-p", prompt
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=180
            )

            if result.returncode != 0:
                return "AI Engine Error: " + result.stderr[-1000:]

            output = result.stdout

            if "ASTRA:" in output:
                output = output.rsplit("ASTRA:", 1)[-1]

            output = output.strip()

            self.history.append(
                f"ASTRA: {output}"
            )

            return output

        except subprocess.TimeoutExpired:
            return "Task timeout. Please try again."

        except Exception as error:
            return f"Error: {error}"

