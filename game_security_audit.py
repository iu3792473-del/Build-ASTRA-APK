#!/usr/bin/env python3
"""
ASTRA Game Security Auditor
Non-destructive audit of exported game events (JSON or JSONL).

Usage:
  python game_security_audit.py sample_events.json
  python game_security_audit.py game_events.jsonl --out astra_security_report.json

Expected event examples:
  {"type":"transaction","transaction_id":"tx-1","player_id":"p1",
   "amount":100,"balance_before":500,"balance_after":600,"status":"success"}
  {"type":"inventory_change","player_id":"p1","item_id":"sword",
   "delta":1,"reason":"purchase","transaction_id":"tx-1"}
  {"type":"permission_check","player_id":"p1","action":"admin_grant",
   "allowed":true,"role":"player"}
  {"type":"mission_state","player_id":"p1","from":"locked","to":"completed"}
  {"type":"data_exposure","player_id":"p1","field":"session_token",
   "audience":"client_log"}

This tool analyzes supplied test/export data only. It does not connect to a
game, send requests, modify accounts, or attempt to extract secrets.
"""
import argparse
import json
from collections import defaultdict
from pathlib import Path
from datetime import datetime, timezone

SENSITIVE_FIELDS = {
    "password", "passwd", "session_token", "access_token",
    "refresh_token", "private_key", "secret", "payment_card"
}
PRIVILEGED_ACTIONS = {"admin_grant", "moderator_grant", "ban_user",
                      "delete_account", "change_server_config"}

def load_events(path):
    raw = Path(path).read_text(encoding="utf-8")
    try:
        obj = json.loads(raw)
        if isinstance(obj, list):
            return obj
        if isinstance(obj, dict) and isinstance(obj.get("events"), list):
            return obj["events"]
        raise ValueError("JSON must be an array or an object with an 'events' array.")
    except json.JSONDecodeError:
        events = []
        for n, line in enumerate(raw.splitlines(), 1):
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError as exc:
                raise ValueError(f"Invalid JSONL at line {n}: {exc}") from exc
        return events

def finding(items, severity, category, title, evidence, recommendation):
    items.append({
        "severity": severity,
        "category": category,
        "title": title,
        "evidence": evidence,
        "recommendation": recommendation
    })

def audit(events):
    findings = []
    tx_ids = defaultdict(list)
    balance_by_player = defaultdict(list)

    for index, event in enumerate(events):
        if not isinstance(event, dict):
            finding(findings, "LOW", "data_quality", "Malformed event",
                    {"event_index": index, "value_type": type(event).__name__},
                    "Export each event as a JSON object.")
            continue

        etype = str(event.get("type", "")).lower()
        txid = event.get("transaction_id")
        if txid:
            tx_ids[str(txid)].append(index)

        if etype == "transaction":
            player = str(event.get("player_id", "unknown"))
            amount = event.get("amount")
            before = event.get("balance_before")
            after = event.get("balance_after")
            status = str(event.get("status", "")).lower()

            if isinstance(amount, (int, float)) and amount < 0:
                finding(findings, "HIGH", "economy",
                        "Negative transaction amount",
                        {"event_index": index, "player_id": player,
                         "amount": amount, "transaction_id": txid},
                        "Validate transaction direction and amount on the server.")
            if isinstance(before, (int, float)) and isinstance(after, (int, float)):
                balance_by_player[player].append((index, before, after))
                if after < 0:
                    finding(findings, "HIGH", "economy",
                            "Negative player balance",
                            {"event_index": index, "player_id": player,
                             "balance_after": after},
                            "Enforce server-side balance invariants and atomic updates.")
                if isinstance(amount, (int, float)) and status == "success":
                    if after != before + amount:
                        finding(findings, "MEDIUM", "economy",
                                "Balance delta does not match transaction amount",
                                {"event_index": index, "player_id": player,
                                 "before": before, "amount": amount,
                                 "after": after},
                                "Review fees, rounding, concurrency and transaction semantics.")

        if etype == "permission_check":
            action = str(event.get("action", ""))
            role = str(event.get("role", "")).lower()
            allowed = event.get("allowed") is True
            if allowed and role in {"player", "guest", "user"} and action in PRIVILEGED_ACTIONS:
                finding(findings, "CRITICAL", "authorization",
                        "Privileged action allowed for non-privileged role",
                        {"event_index": index, "role": role, "action": action,
                         "player_id": event.get("player_id")},
                        "Enforce authorization on the server for every privileged action.")

        if etype == "data_exposure":
            field = str(event.get("field", "")).lower()
            audience = str(event.get("audience", "")).lower()
            if field in SENSITIVE_FIELDS and audience in {
                "client_log", "public_response", "analytics", "chat", "ui"
            }:
                finding(findings, "CRITICAL", "data_exposure",
                        "Sensitive field exposed to client-facing destination",
                        {"event_index": index, "field": field, "audience": audience},
                        "Remove secrets from client-visible payloads and rotate any exposed credentials.")

        if etype == "mission_state":
            old = str(event.get("from", "")).lower()
            new = str(event.get("to", "")).lower()
            if old in {"locked", "not_started"} and new in {"completed", "claimed"}:
                finding(findings, "MEDIUM", "game_logic",
                        "Mission state skipped expected progression",
                        {"event_index": index, "player_id": event.get("player_id"),
                         "from": old, "to": new},
                        "Validate mission prerequisites and state transitions server-side.")

        if etype == "inventory_change":
            delta = event.get("delta")
            reason = str(event.get("reason", "")).lower()
            if isinstance(delta, (int, float)) and delta > 0 and reason in {"unknown", "debug", "client"}:
                finding(findings, "MEDIUM", "inventory",
                        "Inventory increase has an untrusted or unclear reason",
                        {"event_index": index, "player_id": event.get("player_id"),
                         "item_id": event.get("item_id"), "delta": delta,
                         "reason": reason},
                        "Require a server-issued reason and linked authoritative transaction.")

    for txid, indexes in tx_ids.items():
        if len(indexes) > 1:
            finding(findings, "MEDIUM", "transactions",
                    "Repeated transaction identifier",
                    {"transaction_id": txid, "event_indexes": indexes},
                    "Check idempotency handling; repeated IDs should not apply value changes twice.")

    return findings

def main():
    parser = argparse.ArgumentParser(description="ASTRA non-destructive game event auditor")
    parser.add_argument("input", help="JSON array/object or JSONL event export")
    parser.add_argument("--out", default="astra_security_report.json",
                        help="Output report path (default: astra_security_report.json)")
    args = parser.parse_args()

    events = load_events(args.input)
    findings = audit(events)
    counts = {level: sum(1 for f in findings if f["severity"] == level)
              for level in ("CRITICAL", "HIGH", "MEDIUM", "LOW")}
    report = {
        "tool": "ASTRA Game Security Auditor",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "mode": "non_destructive_event_audit",
        "events_analyzed": len(events),
        "finding_count": len(findings),
        "severity_counts": counts,
        "findings": findings,
        "limitations": [
            "This report only evaluates supplied exported events.",
            "It does not prove exploitability or replace authorized runtime testing.",
            "Missing telemetry can hide vulnerabilities."
        ]
    }
    Path(args.out).write_text(json.dumps(report, indent=2, ensure_ascii=False),
                              encoding="utf-8")
    print(f"ASTRA AUDIT COMPLETE | events={len(events)} | findings={len(findings)}")
    print("Severity:", counts)
    print("Report:", Path(args.out).resolve())

if __name__ == "__main__":
    main()
