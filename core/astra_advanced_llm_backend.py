"""Optional llama.cpp adapter. Model output is advisory, never executable."""
import os
import subprocess

class LlamaCppBackend:
    def __init__(self, model_path=None, cli_path=None, timeout=120):
        home = os.path.expanduser("~")
        self.model_path = model_path or os.getenv(
            "ASTRA_MODEL",
            os.path.join(home, "ASTRA", "models", "qwen2.5-1.5b-instruct-q4_k_m.gguf"))
        self.cli_path = cli_path or os.getenv(
            "ASTRA_LLAMA_CLI",
            os.path.join(home, "llama.cpp", "build", "bin", "llama-cli"))
        self.timeout = timeout

    def available(self):
        return os.path.isfile(self.model_path) and os.path.isfile(self.cli_path)

    def generate(self, prompt, max_tokens=350):
        if not self.available():
            return {"status": "unavailable", "text": "",
                    "message": "Local GGUF model or llama-cli path not found."}
        cmd = [self.cli_path, "-m", self.model_path, "-p", prompt,
               "-n", str(max(64, min(int(max_tokens), 700))),
               "-c", "2048", "--temp", "0.3"]
        try:
            result = subprocess.run(cmd, capture_output=True, text=True,
                                    timeout=self.timeout, check=False)
            output = (result.stdout or "").strip()
            if result.returncode != 0:
                return {"status": "error", "text": output,
                        "message": (result.stderr or "llama-cli failed")[-1200:]}
            return {"status": "ok", "text": output, "message": ""}
        except subprocess.TimeoutExpired:
            return {"status": "timeout", "text": "", "message": "Model call timed out."}
        except OSError as exc:
            return {"status": "error", "text": "", "message": str(exc)}
