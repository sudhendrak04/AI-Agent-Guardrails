"""Atomic accounting for controlled offline transactions."""

from dataclasses import dataclass
from threading import Lock
from typing import Literal
from uuid import UUID

type Request = tuple[UUID, int]
type State = Literal["reserved", "spent", "uncertain", "released"]
type Resolution = Literal["confirmed_spent", "confirmed_unsent", "uncertain"]


@dataclass(frozen=True)
class Budget:
    spent: int = 0
    reserved: int = 0
    uncertain: int = 0

    @property
    def occupied(self) -> int:
        return self.spent + self.reserved + self.uncertain


class OfflineAccounting:
    """Model per-hop transitions without transport or dispatch credentials.

    The controller supplies verified synthetic outcomes. A timeout alone cannot
    establish that an uncertain transaction was unsent.
    """

    def __init__(self, limit: int, baseline: Budget = Budget()) -> None:
        if limit < 1 or min(baseline.spent, baseline.reserved, baseline.uncertain) < 0:
            raise ValueError("invalid budget")
        if baseline.occupied > limit:
            raise ValueError("baseline exceeds budget")
        self._limit = limit
        self._budget = baseline
        self._states: dict[Request, State] = {}
        self._approvals: dict[UUID, Request] = {}
        self._lock = Lock()

    def snapshot(self) -> Budget:
        with self._lock:
            return self._budget

    def status(self, request: Request) -> State | None:
        with self._lock:
            return self._states.get(request)

    def approval_status(self, approval_id: UUID) -> State | None:
        with self._lock:
            request = self._approvals.get(approval_id)
            return self._states[request] if request is not None else None

    def reserve(self, request: Request, *, approval_id: UUID | None = None) -> str | None:
        """Hold a slot and exclusively bind any grant in one transition."""
        with self._lock:
            if approval_id is not None and approval_id in self._approvals:
                return "APPROVAL_ALREADY_USED"
            if request in self._states:
                return "REQUEST_ALREADY_ACCOUNTED"
            before = self._budget
            if before.occupied >= self._limit:
                return "REQUEST_BUDGET_EXHAUSTED"
            self._states[request] = "reserved"
            self._budget = Budget(before.spent, before.reserved + 1, before.uncertain)
            if approval_id is not None:
                self._approvals[approval_id] = request
            return None

    def resolve(self, request: Request, outcome: Resolution) -> bool:
        """Move one R or U charge. Duplicate or stale resolutions have no effect."""
        with self._lock:
            previous = self._states.get(request)
            if previous not in ("reserved", "uncertain"):
                return False
            if previous == "uncertain" and outcome == "uncertain":
                return False
            before = self._budget
            spent = before.spent
            reserved = before.reserved - int(previous == "reserved")
            uncertain = before.uncertain - int(previous == "uncertain")
            if outcome == "confirmed_spent":
                self._states[request] = "spent"
                spent += 1
            elif outcome == "confirmed_unsent":
                self._states[request] = "released"
            elif outcome == "uncertain":
                self._states[request] = "uncertain"
                uncertain += 1
            else:
                raise ValueError("unrecognized resolution")
            self._budget = Budget(spent, reserved, uncertain)
            return True
