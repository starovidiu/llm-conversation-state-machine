"""Reduced synchronous, in-memory reference; not production code."""
from dataclasses import dataclass, field

@dataclass
class Bookings:
    active: set = field(default_factory=lambda: {"B-1042"})
    refunds: list = field(default_factory=list)
    seen: set = field(default_factory=set)

    def cancel(self, booking_id, key, enforce=True):
        if enforce and key in self.seen:
            return "duplicate_ignored"
        self.seen.add(key)
        self.refunds.append(booking_id)
        self.active.discard(booking_id)
        return "ok"

SYNTHETIC_INTERPRETATION = {
    "intents": ["cancel", "book"],
    "slots": {"cancel_date": "Thu", "book_date": "Fri"},
}

def stub(_):
    return SYNTHETIC_INTERPRETATION

class Machine:
    def __init__(self, bookings, interpret=stub, state="AWAIT_INPUT",
                 guard=True, idempotency=True):
        self.bookings = bookings
        self.interpret = interpret
        self.state = state
        self.guard = guard
        self.idempotency = idempotency
        self.path = []
        self.llm_calls = 0
        self.key = "conv42:cancel:1"  # fixed fixture, not a production key

    def move(self, event, target):
        self.path.append((self.state, event, target))
        self.state = target

    def send(self, event, payload=None):
        if self.state == "AWAIT_INPUT" and event == "USER_MESSAGE":
            self.llm_calls += 1
            result = self.interpret(payload)
            slots = result["slots"]
            if (result["intents"] != ["cancel", "book"] or
                not slots.get("cancel_date") or not slots.get("book_date")):
                return "unsupported"
            self.move(event, "CONFIRM_CANCEL")
            self.llm_calls += 1  # simulated confirmation draft
        elif self.state == "CONFIRM_CANCEL" and event == "USER_YES":
            self.move(event, "EXECUTE_CANCEL")
            if self.guard and "B-1042" not in self.bookings.active:
                if self.key not in self.bookings.seen:
                    self.move("UNEXPECTED_INACTIVE", "HOLD")
                    return "hold"
                outcome = "ALREADY_APPLIED"
            else:
                result = self.bookings.cancel("B-1042", self.key, self.idempotency)
                outcome = "ALREADY_APPLIED" if result == "duplicate_ignored" else "CANCEL_OK"
            self.move(outcome, "BOOK_NEW")
            self.llm_calls += 1  # simulated request for time preference
        else:
            self.path.append((self.state, event, "REJECTED"))
            return "rejected"
        return "ok"
