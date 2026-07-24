#
# status.py
#
# Status values and allowed transitions
#
from enum import StrEnum

class Status(StrEnum):
    QUEUED = "QUEUED"
    PENDING = "PENDING"
    CALLBACK = "CALLBACK"
    ACCEPTED = "ACCEPTED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"

ALLOWED_TRANSITIONS: dict[Status, set[Status]] = {
    Status.QUEUED:    {Status.PENDING, Status.CANCELLED, Status.FAILED},
    Status.PENDING:   {Status.ACCEPTED, Status.REJECTED, Status.CALLBACK, Status.CANCELLED, Status.FAILED},
    Status.CALLBACK:  {Status.ACCEPTED, Status.REJECTED, Status.CANCELLED},
    # ACCEPTED -> COMPLETED is optional: use it only if you want a
    # separate manual step marking that the install itself happened.
    # If you don't need that, just leave requests sitting in ACCEPTED
    # -- nothing else in the app requires COMPLETED to ever be used.
    Status.ACCEPTED:  {Status.COMPLETED},
    Status.REJECTED:  set(),
    Status.CANCELLED: set(),
    Status.COMPLETED: set(),
    Status.FAILED:    set(),
}


def can_transition(current: Status, target: Status) -> bool:
    return target in ALLOWED_TRANSITIONS.get(current, set())
