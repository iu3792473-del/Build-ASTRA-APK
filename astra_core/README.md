# ASTRA core — hypothesis/verification rebuild

A fresh implementation of the three pieces you said were generic/unverified:
`autonomous_bug_engine`, `hypothesis_engine`, `reasoning_engine` — plus the
scope/authorization layer that makes live testing safe to automate.

## Why the old output was generic (likely)

Small local models (1.5B, Q4) default to vague prose when asked an
open-ended question with no code to ground against and nothing checking
whether two answers are actually different. Three concrete fixes are in
`hypothesis_engine.py`:

1. **Narrow, repeated prompts** — one fixed taxonomy of 10 vulnerability
   categories, one focused question per (component, category) pair, instead
   of "find bugs."
2. **Code-grounded prompts** — the component's actual source is embedded in
   the prompt, and the model is told to name a specific field/function.
3. **Dedup + generic-phrase filter** — `_is_near_duplicate` (difflib ratio)
   and `_is_generic` reject/retry outputs that collapse into stock phrases.

## Files

- `scope_gate.py` — authorization checkpoint. Static audit is always
  allowed; live read-only probes need a declared scope; state-changing PoCs
  (e.g. "add currency") need a *separate, explicit, per-action* confirmation
  that scope alone can never satisfy.
- `llm_backend.py` — swappable model interface. `LlamaCppBackend` wraps
  llama-cpp-python against your GGUF; `MockBackend` is for testing logic
  without a model.
- `hypothesis_engine.py` — the generic-output fix, described above.
- `verification_engine.py` — turns UNVERIFIED into CONFIRMED/REFUTED via a
  static independent re-check and/or a live test (gated by scope_gate).
- `report_generator.py` — only CONFIRMED hypotheses are reported as
  findings; everything else is listed separately as unverified leads.
- `demo_run.py` — proven working end-to-end with MockBackend (see output
  below). Swap in `LlamaCppBackend` to run for real.

## Wiring into Termux with your real model

```python
from llm_backend import LlamaCppBackend
backend = LlamaCppBackend(
    model_path="/data/data/com.termux/files/home/models/qwen2.5-1.5b-instruct-q4_k_m.gguf",
    n_ctx=4096, n_threads=4,   # tune n_threads to your Pad 2's core count
)
```

Everything else in `demo_run.py` stays the same — only the backend changes.

## traffic_analysis_engine.py — for your own RP game, black-box style

If you only have the client (no server source) for your own game, play it
as a normal new player with **mitmproxy** or **Burp Suite** running, export
the capture, and feed it here instead of source code:

```python
from traffic_analysis_engine import load_har, TrafficAnalysisEngine
exchanges = load_har("my_capture.har")          # or load_mitmproxy_json(...)
engine = TrafficAnalysisEngine(backend, scope_gate)
hypotheses = engine.analyze(exchanges, scope_id)  # scope_id from OWNED_PROJECT scope
```

It groups requests by endpoint, filters to the interesting ones (wallet,
purchase, inventory, auth, etc.), and runs the same taxonomy-driven,
dedup-checked prompting as `hypothesis_engine.py` — just grounded in real
request/response pairs instead of source code. Verified end-to-end with a
mock HAR capture (duplicate reward-code redemption correctly flagged).

**Only for OWNED_PROJECT / AUTHORIZED_BOUNTY scopes.** It refuses to run
against a static-only or undeclared scope, since analyzing captured traffic
presumes you were authorized to capture it in the first place.

## What's NOT included yet, on purpose

This is the audited, fixed core for the three files you flagged — not a
drop-in replacement for your other 15 engine files (`main.py`,
`research_engine.py`, `web_research_engine.py`, etc.). Send those next and
I'll audit them against this same pattern (generic output, missing
grounding, unchecked live actions) rather than rewriting them blind.

## Verified run (MockBackend, no real model needed to check logic)

```
Scope declared: ...-...-... (owned_project)
Generated 1 distinct hypotheses:
  [input_validation_gap] MOCK: unvalidated quantity field may allow negative values (confidence 0.40)
Static re-check -> unverified: Independent re-derivation found no concrete issue...
Attempt live PoC with scope only (no explicit confirm): allowed=False
  Reason: State-changing PoC requires a separate, explicit confirmation...
Live verify (confirmed scope + explicit confirm) -> confirmed
  Live test executed under authorized scope; result: reproduced.
```

Note the static re-check correctly came back UNVERIFIED (the mock's second
draw didn't match the first) — that's the independent-verification gate
doing its job, not a bug in this demo.
