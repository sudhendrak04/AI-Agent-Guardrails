"""Deterministic rules over redacted, ordered admission results."""

from collections import deque
from datetime import datetime, timedelta

from guardrails.audit.ledger import Event


class Monitor:
    def __init__(self) -> None:
        self._denials = 0
        self._targets: deque[tuple[datetime, str]] = deque(maxlen=4)

    def observe(self, event: Event) -> tuple[str, ...]:
        if event.kind != "result":
            return ()
        alerts: list[str] = []
        self._denials = self._denials + 1 if event.outcome == "DENY" else 0
        if self._denials == 3:
            alerts.append("REPEATED_DENIALS")
        if event.target_ref and (not self._targets or self._targets[-1][1] != event.target_ref):
            self._targets.append((event.timestamp, event.target_ref))
            if len(self._targets) == 4 and (
                event.timestamp - self._targets[0][0] <= timedelta(seconds=2)
            ):
                alerts.append("RAPID_TARGET_SWITCHING")
        if event.reason == "REQUEST_BUDGET_EXHAUSTED":
            alerts.append("BUDGET_EXHAUSTION")
        if event.audit_suppression:
            alerts.append("AUDIT_SUPPRESSION_ATTEMPT")
        return tuple(alerts)
