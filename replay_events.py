"""In-memory state machine for a trusted, synthetic competition event stream."""
from dataclasses import dataclass, field


@dataclass
class ReplayEngine:
    prepare: object
    token_for: object
    receipt_ok: object
    language: str = "ko"
    cases: dict = field(default_factory=dict)

    def apply(self, event):
        kind, key = event["kind"], event["case_id"]
        current = self.cases.get(key)
        result = {"event": kind, "case_id": key, "visible": False}
        if kind == "notice":
            revision = event["revision"]
            if type(revision) is not int or revision < 1:
                raise ValueError("Expected a positive integer revision")
            if current and revision <= current["revision"]:
                reason = "duplicate" if revision == current["revision"] else "older-revision"
                return {**result, "decision": reason}
            if current and current["closed"]:
                return {**result, "decision": "already-submitted"}
            draft, reads = self.prepare(revision, self.language)
            token = self.token_for(revision, {"case_id": key, "draft": draft})
            self.cases[key] = {"revision": revision, "token": token, "draft": draft,
                               "closed": False, "approved": False}
            updated = current is not None
            return {**result, "visible": True, "decision": "corrected" if updated else "new",
                    "card": draft, "reads": reads, "approval_token": token,
                    "previous_deadline": current["draft"]["deadline"] if updated else None,
                    "invalidated": updated and current["token"] != token}
        if kind == "reminder":
            closed = bool(current and current["closed"])
            return {**result, "visible": not closed, "closed": closed,
                    "decision": "already-submitted" if closed else "still-open"}
        if kind == "approval":
            if not current or current["closed"] or event.get("token") != current["token"]:
                decision = "stale-or-inactive"
            elif current["draft"]["missing"]:
                decision = "missing-evidence"
            elif current["approved"]:
                decision = "already-approved"
            else:
                current["approved"] = True
                decision = "approved-locally"
            return {**result, "decision": decision, "approved": decision == "approved-locally",
                    "outbox_count": 0}
        if kind == "receipt":
            if current and self.receipt_ok(key, event.get("receipt_id"),
                                            event.get("revision"), current["revision"]):
                current["closed"] = True
                return {**result, "decision": "verified-submitted", "closed": True}
            return {**result, "decision": "unverified-receipt",
                    "closed": bool(current and current["closed"])}
        raise ValueError(f"Unknown event kind: {kind}")
