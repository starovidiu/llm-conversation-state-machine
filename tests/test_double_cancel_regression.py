from machine import Bookings, Machine

MESSAGE = "Cancel my Thursday appointment and book me Friday instead."

def run(bookings, **kwargs):
    m = Machine(bookings, **kwargs)
    m.send("USER_MESSAGE", MESSAGE)
    m.send("USER_YES")
    return m

def test_expected_path():
    b = Bookings()
    m = run(b)
    assert m.path == [
        ("AWAIT_INPUT", "USER_MESSAGE", "CONFIRM_CANCEL"),
        ("CONFIRM_CANCEL", "USER_YES", "EXECUTE_CANCEL"),
        ("EXECUTE_CANCEL", "CANCEL_OK", "BOOK_NEW"),
    ]
    assert b.refunds == ["B-1042"]
    assert m.llm_calls == 3

def test_retry_preserves_pending_booking():
    b = Bookings()
    run(b)
    retry = Machine(b, state="CONFIRM_CANCEL")
    retry.send("USER_YES")
    assert retry.state == "BOOK_NEW"
    assert retry.path[-1][1] == "ALREADY_APPLIED"
    assert b.refunds == ["B-1042"]

def test_duplicate_yes_rejected():
    b = Bookings()
    m = run(b)
    assert m.send("USER_YES") == "rejected"
    assert m.state == "BOOK_NEW"
    assert b.refunds == ["B-1042"]

def test_without_safeguards_duplicates():
    b = Bookings()
    run(b, guard=False, idempotency=False)
    retry = Machine(b, state="CONFIRM_CANCEL", guard=False, idempotency=False)
    retry.send("USER_YES")
    assert b.refunds == ["B-1042", "B-1042"]

def test_idempotency_without_guard():
    b = Bookings()
    run(b, guard=False)
    Machine(b, state="CONFIRM_CANCEL", guard=False).send("USER_YES")
    assert b.refunds == ["B-1042"]

def test_guard_without_idempotency():
    b = Bookings()
    run(b, idempotency=False)
    Machine(b, state="CONFIRM_CANCEL", idempotency=False).send("USER_YES")
    assert b.refunds == ["B-1042"]

def test_repeatable_fresh_fixture():
    assert run(Bookings()).path == run(Bookings()).path

def test_unrelated_inactive_booking_holds():
    b = Bookings(active=set())
    m = run(b)
    assert m.state == "HOLD"
    assert not b.refunds

def test_tool_deduplicates_directly():
    b = Bookings()
    assert b.cancel("B-1042", "key") == "ok"
    assert b.cancel("B-1042", "key") == "duplicate_ignored"
    assert b.refunds == ["B-1042"]
