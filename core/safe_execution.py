from pathlib import Path
from datetime import datetime, timedelta
import json
import secrets

class AstraSafeExecution:
    def __init__(self, registry, approval_dir=None, ttl_minutes=15):
        self.registry = registry
        self.directory = Path(approval_dir) if approval_dir else Path.home() / "ASTRA" / "approvals"
        self.directory.mkdir(parents=True, exist_ok=True)
        self.ttl = timedelta(minutes=max(1, int(ttl_minutes)))
        self.audit_file = self.directory / "execution_audit.jsonl"

    def _audit(self, event, token, tool, status, details=""):
        row = {
            "time": datetime.now().isoformat(),
            "event": event,
            "token": token,
            "tool": tool,
            "status": status,
            "details": str(details)[:500]
        }
        with self.audit_file.open("a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    def _save(self, record):
        path = self.directory / (record["token"] + ".json")
        temp = path.with_suffix(".tmp")
        temp.write_text(json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        temp.replace(path)

    def propose(self, tool_name, arguments):
        if not isinstance(tool_name, str) or not tool_name.strip():
            return {"status": "error", "message": "Tool name is required."}
        if not isinstance(arguments, dict):
            return {"status": "error", "message": "Arguments must be a JSON object."}
        try:
            tool = self.registry.get_tool(tool_name.strip())
        except Exception as exc:
            return {"status": "error", "message": f"Tool lookup failed: {exc}"}
        if tool is None:
            return {"status": "error", "message": "Unknown tool. Only registered ASTRA tools can be proposed."}
        token = secrets.token_urlsafe(12)
        record = {
            "token": token,
            "tool": tool_name.strip(),
            "arguments": arguments,
            "status": "pending",
            "created_at": datetime.now().isoformat(),
            "expires_at": (datetime.now() + self.ttl).isoformat()
        }
        self._save(record)
        self._audit("proposed", token, tool_name, "pending", "Awaiting exact-token approval")
        return {
            "status": "pending_approval",
            "token": token,
            "tool": tool_name,
            "arguments": arguments,
            "expires_in_minutes": int(self.ttl.total_seconds() // 60),
            "message": "Review the exact tool and arguments, then approve this token."
        }

    def approve(self, token):
        if not isinstance(token, str) or not token.strip():
            return {"status": "error", "message": "Approval token is required."}
        path = self.directory / (token.strip() + ".json")
        if not path.is_file():
            return {"status": "error", "message": "Approval token not found."}
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {"status": "error", "message": "Approval record is unreadable."}
        if record.get("status") != "pending":
            return {"status": "blocked", "message": "Token is no longer pending and cannot be reused."}
        try:
            expiry = datetime.fromisoformat(record["expires_at"])
        except Exception:
            return {"status": "error", "message": "Invalid token expiry."}
        if datetime.now() > expiry:
            record["status"] = "expired"
            self._save(record)
            self._audit("approval", token, record.get("tool", ""), "expired")
            return {"status": "expired", "message": "Approval token expired. Create a new proposal."}
        try:
            result = self.registry.execute(
                record["tool"],
                record.get("arguments", {}),
                approved=True
            )
            record["status"] = "executed"
            record["executed_at"] = datetime.now().isoformat()
            record["result"] = result
            self._save(record)
            self._audit("execution", token, record["tool"], "executed", result)
            return {"status": "executed", "tool": record["tool"], "result": result}
        except Exception as exc:
            record["status"] = "failed"
            record["error"] = str(exc)
            self._save(record)
            self._audit("execution", token, record.get("tool", ""), "failed", exc)
            return {"status": "failed", "message": str(exc)}

    def reject(self, token):
        if not isinstance(token, str) or not token.strip():
            return {"status": "error", "message": "Approval token is required."}
        path = self.directory / (token.strip() + ".json")
        if not path.is_file():
            return {"status": "error", "message": "Approval token not found."}
        try:
            record = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return {"status": "error", "message": "Approval record is unreadable."}
        if record.get("status") != "pending":
            return {"status": "blocked", "message": "Only pending proposals can be rejected."}
        record["status"] = "rejected"
        record["rejected_at"] = datetime.now().isoformat()
        self._save(record)
        self._audit("rejection", token, record.get("tool", ""), "rejected")
        return {"status": "rejected", "tool": record.get("tool")}
