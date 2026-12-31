"""
llm_backend.py
===============
Thin, swappable interface between ASTRA's reasoning code and whatever model
actually runs. This exists so hypothesis_engine / reasoning_engine never
hardcode a prompt format or a specific runtime — swap Qwen for another GGUF,
or local for a cloud API, by writing one new class.

Ship with:
  - LlamaCppBackend: wraps llama-cpp-python against your local GGUF.
  - MockBackend: deterministic stand-in used by the test suite (no GPU/model
    needed) so engine logic can be verified independent of model quality.
"""

from __future__ import annotations
import json
import re
from abc import ABC, abstractmethod
from typing import Optional


class LLMBackend(ABC):
    @abstractmethod
    def complete(self, system: str, user: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        """Return raw text completion. Callers handle their own JSON parsing/retries."""
        raise NotImplementedError

    def complete_json(self, system: str, user: str, max_tokens: int = 512,
                       temperature: float = 0.4, retries: int = 2) -> Optional[dict]:
        """
        Convenience wrapper: ask for JSON, parse it, retry with a stricter
        instruction if parsing fails. Returns None (never raises) if every
        attempt fails — callers must handle None explicitly rather than
        assume success, per ASTRA's 'no fabricated success' rule.
        """
        strict_suffix = (
            "\n\nRespond with ONLY a single valid JSON object. "
            "No prose, no markdown fences, no explanation before or after."
        )
        last_raw = ""
        for attempt in range(retries + 1):
            prompt = user if attempt == 0 else user + strict_suffix
            raw = self.complete(system, prompt, max_tokens=max_tokens, temperature=temperature)
            last_raw = raw
            parsed = self._extract_json(raw)
            if parsed is not None:
                return parsed
        return None

    @staticmethod
    def _extract_json(text: str) -> Optional[dict]:
        text = text.strip()
        # Strip markdown fences if the model added them anyway.
        text = re.sub(r"^```(json)?", "", text).strip()
        text = re.sub(r"```$", "", text).strip()
        # Find the first {...} block if there's leading/trailing prose.
        match = re.search(r"\{.*\}", text, re.DOTALL)
        candidate = match.group(0) if match else text
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            return None


class LlamaCppBackend(LLMBackend):
    """
    Wraps llama-cpp-python against a local GGUF model (e.g. Qwen2.5-1.5B-Instruct
    Q4_K_M). Tuned defaults for a 6GB-RAM Android/Termux environment.

    Install: pip install llama-cpp-python --break-system-packages
    """

    def __init__(self, model_path: str, n_ctx: int = 4096, n_threads: int = 4,
                 n_gpu_layers: int = 0):
        try:
            from llama_cpp import Llama
        except ImportError as e:
            raise ImportError(
                "llama-cpp-python is required. Install with: "
                "pip install llama-cpp-python --break-system-packages"
            ) from e
        self._llm = Llama(
            model_path=model_path,
            n_ctx=n_ctx,
            n_threads=n_threads,
            n_gpu_layers=n_gpu_layers,
            verbose=False,
        )

    def complete(self, system: str, user: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        messages = [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ]
        result = self._llm.create_chat_completion(
            messages=messages,
            max_tokens=max_tokens,
            temperature=temperature,
        )
        return result["choices"][0]["message"]["content"]


class MockBackend(LLMBackend):
    """
    Deterministic backend for testing engine logic without a real model.
    Returns a structurally valid but clearly-labeled mock response so tests
    can assert on the pipeline's handling of good/bad model output, not on
    actual model quality.
    """

    def __init__(self, canned: Optional[dict] = None, fail_times: int = 0):
        self.canned = canned
        self.fail_times = fail_times
        self._calls = 0

    def complete(self, system: str, user: str, max_tokens: int = 512, temperature: float = 0.7) -> str:
        self._calls += 1
        if self._calls <= self.fail_times:
            return "I think there might be some issues with this component."  # deliberately bad/generic
        if self.canned is not None:
            return json.dumps(self.canned)
        return json.dumps({
            "hypothesis": "MOCK: unvalidated quantity field may allow negative values",
            "mechanism": "Server trusts client-supplied quantity without range check before balance update",
            "preconditions": ["client can set arbitrary numeric field", "no server-side min/max clamp found"],
            "evidence_for": ["no validation call found between parse and apply"],
            "evidence_against": [],
            "validation_method": "Submit a request with quantity=-1 in an owned test environment and observe balance delta",
            "confidence": 0.4,
        })
