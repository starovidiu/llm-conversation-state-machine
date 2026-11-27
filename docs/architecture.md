# Architecture and guarantees

```mermaid
flowchart TD
 A[AWAIT_INPUT] -->|USER_MESSAGE + valid fixture slots| B[CONFIRM_CANCEL]
 B -->|USER_YES| C[EXECUTE_CANCEL]
 C -->|CANCEL_OK or ALREADY_APPLIED| D[BOOK_NEW]
 C -->|UNEXPECTED_INACTIVE| E[HOLD]
```

Illustrative diagram of the reduced implementation. The confirmation handler authorizes cancellation and the tool independently checks a stable operation key. An already-applied operation proceeds to the pending booking step; an inactive booking without evidence of the same operation goes to HOLD. Unsupported events are rejected. Slot checks are minimal fixture checks, not complete business validation.

The reference retains the same in-memory booking store across a simulated stale-state retry. It does not restore a process after a crash. In production, use durable operation identifiers, atomic state/operation recording where possible, provider-side idempotency and reconciliation for uncertain external outcomes. Guard checks alone are subject to races. Replay must preserve initial state, decision-relevant recorded inputs, business state and transition version and must not rerun side effects. The fresh-fixture test is not a historical replay engine.

A synthetic narrative supplies fourteen model calls before and three simulated calls after; no cost, latency or production improvement is inferred.
