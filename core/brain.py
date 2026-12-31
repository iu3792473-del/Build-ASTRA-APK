
import subprocess
from collections import deque

try:
    from .config import (
        MODEL_PATH,
        LLAMA_CLI,
        CONTEXT_SIZE,
        MAX_TOKENS,
        SYSTEM_PROMPT
    )
except ImportError:
    from config import (
        MODEL_PATH,
        LLAMA_CLI,
        CONTEXT_SIZE,
        MAX_TOKENS,
        SYSTEM_PROMPT
    )


class AstraBrain:

    def __init__(self):
        self.history = deque(maxlen=16)
        self.timeout = 180

        self.system_prompt = SYSTEM_PROMPT + """

You are ASTRA, an intelligent task-oriented AI agent.

CORE INTELLIGENCE:
- Understand the user's actual intention.
- Understand Hindi, Hinglish and English.
- Break complex objectives into logical steps.
- Identify missing information before proceeding.
- Use conversation history when relevant.
- Remember confirmed facts and distinguish assumptions.
- Choose the simplest effective solution.
- Detect contradictions and correct mistakes.
- Never invent tool results or claim actions were completed.

RESPONSE STYLE:
- Be concise and practical.
- Respond in the user's language.
- Explain technical steps clearly.
- Ask before modifying files or performing external actions.
- Verify results before reporting success.
"""

    def think(self, user_message, max_tokens=None):

        prompt = (
            self.system_prompt
            + "\n\nConversation:\n"
        )

        for user, assistant in self.history:
            prompt += f"\nUser: {user}\nASTRA: {assistant}"

        prompt += f"\nUser: {user_message}\nASTRA:"

        command = [
            str(LLAMA_CLI),
            "-m", str(MODEL_PATH),
            "-c", str(CONTEXT_SIZE),
            "-n", str(max_tokens or MAX_TOKENS),
            "-t", "4",
            "-p", prompt,
            "--no-display-prompt"
        ]

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=self.timeout
            )

            if result.returncode != 0:
                return "Model Error: " + result.stderr[-1000:]

            response = result.stdout.strip()

            if not response:
                response = "I couldn't generate a response."

            self.history.append((user_message, response))

            return response

        except subprocess.TimeoutExpired:
            return "Model timed out."

        except Exception as error:
            return f"Brain Error: {error}"

