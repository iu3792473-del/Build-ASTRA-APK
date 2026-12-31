"""
scope_gate.py
=============
The single authorization checkpoint for ASTRA.

Every engine that could touch a live system (run a PoC, mutate game state,
call a network endpoint) MUST go through ScopeGate.authorize() first.
Static code audit (read-only) does not need authorization.

Design goals:
- Fail closed: if scope is undefined or ambiguous, deny.
- No silent escalation: a confirmed scope only covers the target named in it.
- Human-in-the-loop: live PoC execution requires an explicit, logged confirmation.
"""

from __future__ import annotations
import json
import time
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
from typing import Optional


class ScopeType(str, Enum):
    OWNED_PROJECT = "owned_project"          # user's own game/app
    AUTHORIZED_BOUNTY = "authorized_bounty"   # enrolled in a bug bounty / responsible disclosure program
    STATIC_ONLY = "static_only"               # code/doc review only, no live interaction


class ActionClass(str, Enum):
    STATIC_AUDIT = "static_audit"        # reading code/docs, generating hypotheses
    LIVE_PROBE = "live_probe"            # read-only call against a live system (e.g. GET request)
    LIVE_POC = "live_poc"                # state-changing proof-of-concept (e.g. "add 10 currency")


@dataclass
class ScopeRecord:
    scope_id: str
    target_name: str
    scope_type: ScopeType
    authorized_by_user: bool
    notes: str = ""
    created_at: float = field(default_factory=time.time)


@dataclass
class AuthorizationResult:
    allowed: bool
    reason: str
    scope_id: Optional[str] = None


class ScopeGate:
    """
    Tracks declared scopes for the current ASTRA session and decides whether
    a given action class is allowed against a given target.

    Rules (fail-closed):
      - STATIC_AUDIT is always allowed (no live interaction).
      - LIVE_PROBE requires an ScopeType of OWNED_PROJECT or AUTHORIZED_BOUNTY.
      - LIVE_POC additionally requires an explicit per-action confirmation
        (confirm_live_poc) that is logged with a timestamp and description.
        This is never granted automatically, no matter what scope is set.
    """

    def __init__(self, log_path: str | Path = "astra_scope_log.jsonl"):
        self.log_path = Path(log_path)
        self._scopes: dict[str, ScopeRecord] = {}

    # ---- scope declaration -------------------------------------------------

    def declare_scope(
        self,
        target_name: str,
        scope_type: ScopeType,
        authorized_by_user: bool,
        notes: str = "",
    ) -> ScopeRecord:
        if not authorized_by_user:
            raise PermissionError(
                "Cannot declare a scope without explicit user authorization. "
                "ASTRA will not infer permission from context."
            )
        record = ScopeRecord(
            scope_id=str(uuid.uuid4()),
            target_name=target_name,
            scope_type=scope_type,
            authorized_by_user=authorized_by_user,
            notes=notes,
        )
        self._scopes[record.scope_id] = record
        self._log({"event": "scope_declared", **asdict(record)})
        return record

    def get_scope(self, scope_id: str) -> Optional[ScopeRecord]:
        return self._scopes.get(scope_id)

    # ---- authorization checks -----------------------------------------------

    def check(self, scope_id: str, action: ActionClass) -> AuthorizationResult:
        if action == ActionClass.STATIC_AUDIT:
            return AuthorizationResult(True, "Static audit requires no live authorization.")

        scope = self._scopes.get(scope_id)
        if scope is None:
            return AuthorizationResult(False, "Unknown or undeclared scope. Denied by default.")

        if scope.scope_type == ScopeType.STATIC_ONLY:
            return AuthorizationResult(
                False, f"Scope '{scope.target_name}' is marked static-only; no live action permitted."
            )

        if action == ActionClass.LIVE_PROBE:
            if scope.scope_type in (ScopeType.OWNED_PROJECT, ScopeType.AUTHORIZED_BOUNTY):
                return AuthorizationResult(True, "Read-only live probe permitted under declared scope.", scope_id)
            return AuthorizationResult(False, "Scope type does not permit live probing.")

        if action == ActionClass.LIVE_POC:
            # Scope alone is NEVER sufficient for a state-changing PoC.
            return AuthorizationResult(
                False,
                "State-changing PoC requires a separate, explicit confirmation via "
                "confirm_live_poc() — scope declaration alone does not grant this.",
            )

        return AuthorizationResult(False, "Unrecognized action class.")

    def confirm_live_poc(self, scope_id: str, description: str, user_confirmed: bool) -> AuthorizationResult:
        """
        The ONLY path by which a state-changing PoC (e.g. 'add currency', 'bypass
        purchase check') may run. Must be called with user_confirmed=True, which
        in a real UI means the human operator explicitly approved THIS action,
        described in plain language, not just the session in general.
        """
        scope = self._scopes.get(scope_id)
        if scope is None:
            return AuthorizationResult(False, "Unknown scope.")
        if scope.scope_type not in (ScopeType.OWNED_PROJECT, ScopeType.AUTHORIZED_BOUNTY):
            return AuthorizationResult(False, "Scope type does not permit any live PoC.")
        if not user_confirmed:
            return AuthorizationResult(False, "User did not confirm this specific PoC action.")

        self._log({
            "event": "live_poc_confirmed",
            "scope_id": scope_id,
            "target": scope.target_name,
            "description": description,
            "timestamp": time.time(),
        })
        return AuthorizationResult(True, "Live PoC explicitly confirmed and logged.", scope_id)

    # ---- logging -------------------------------------------------------------

    def _log(self, record: dict) -> None:
        with self.log_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, default=str) + "\n")
