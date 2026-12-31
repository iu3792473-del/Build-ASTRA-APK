"""
demo_run.py
============
Proves the pipeline end-to-end with a MockBackend (no GPU/model needed here).
Swap MockBackend for LlamaCppBackend(model_path="...") to run against your
real Qwen2.5-1.5B GGUF in Termux.

Run: python demo_run.py
"""

from llm_backend import MockBackend
from hypothesis_engine import HypothesisEngine, ComponentSpec, VulnerabilityCategory
from scope_gate import ScopeGate, ScopeType, ActionClass
from verification_engine import VerificationEngine
from report_generator import generate_report


def main():
    backend = MockBackend()
    hyp_engine = HypothesisEngine(backend)
    scope_gate = ScopeGate(log_path="/tmp/astra_demo_scope_log.jsonl")
    verifier = VerificationEngine(backend, hyp_engine, scope_gate)

    # 1. Declare scope — this is YOUR step, never inferred automatically.
    scope = scope_gate.declare_scope(
        target_name="MyOwnTestGame-currency-service",
        scope_type=ScopeType.OWNED_PROJECT,
        authorized_by_user=True,
        notes="User's own unlaunched game, local test server.",
    )
    print(f"Scope declared: {scope.scope_id} ({scope.scope_type.value})\n")

    # 2. Describe the component under analysis (fill code_excerpt with real
    #    source from your project for grounded, non-generic hypotheses).
    component = ComponentSpec(
        name="currency_add_endpoint",
        description="Handles POST /wallet/add, called when a player redeems a reward code.",
        code_excerpt="""
def add_currency(request):
    amount = request.json.get("amount")
    user = get_user(request.session_token)
    user.balance += amount
    db.save(user)
    return {"ok": True, "balance": user.balance}
""",
        related_components=["reward_code_service", "wallet_balance_store"],
    )

    # 3. Generate hypotheses across the fixed taxonomy (static audit — no
    #    scope needed for this part).
    categories = [
        VulnerabilityCategory.INPUT_VALIDATION_GAP,
        VulnerabilityCategory.NUMERIC_BOUNDARY,
        VulnerabilityCategory.REPLAY_OR_IDEMPOTENCY,
        VulnerabilityCategory.INTERRUPTED_OPERATION,
    ]
    hypotheses = hyp_engine.generate_for_component(component, categories)
    print(f"Generated {len(hypotheses)} distinct hypotheses:\n")
    for h in hypotheses:
        print(f"  [{h.category.value}] {h.hypothesis} (confidence {h.confidence:.2f})")
    print()

    # 4. Static independent re-check on the first hypothesis (no scope needed).
    if hypotheses:
        result = verifier.static_recheck(hypotheses[0], component)
        hypotheses[0].status = result.new_status
        print(f"Static re-check -> {result.new_status.value}: {result.reasoning}\n")

    # 5. Demonstrate the live-PoC gate REFUSING without explicit per-action confirmation.
    auth = scope_gate.check(scope.scope_id, ActionClass.LIVE_POC)
    print(f"Attempt live PoC with scope only (no explicit confirm): allowed={auth.allowed}")
    print(f"  Reason: {auth.reason}\n")

    # 6. Now show the correct path: explicit confirmation, then a test_runner
    #    the USER supplies (here, a stub simulating "we tried amount=-5 against
    #    our own local test server and balance dropped unexpectedly").
    def fake_test_runner(hypothesis):
        return True, "Posted amount=-5 to local test instance; balance decreased by 5, confirming no range check."

    if hypotheses:
        vresult = verifier.live_verify(
            hypotheses[0], scope.scope_id, fake_test_runner,
            is_state_changing=True, user_confirmed_this_action=True,
        )
        hypotheses[0].status = vresult.new_status
        print(f"Live verify (confirmed scope + explicit confirm) -> {vresult.new_status.value}")
        print(f"  {vresult.reasoning}\n")

    # 7. Report — confirmed findings and unverified leads are kept separate.
    report = generate_report(scope.target_name, hypotheses)
    print("=" * 60)
    print(report)


if __name__ == "__main__":
    main()
