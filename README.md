# LLM Conversation State Machine

**Probabilistic interpretation does not require probabilistic ownership of control flow.**

A reduced executable demonstration accompanying a Medium article about replacing model-directed conversational orchestration with application-owned transitions. The booking scenario and before/after traces are synthetic reconstructions, never production logs.

## Run locally

Requires Python 3.10+.

```sh
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest -v
```

## What is demonstrated

Nine tests cover the expected path, a stale-state retry, duplicate confirmation, a control with both safeguards disabled, independent guard and idempotency checks, repeatable fresh fixtures, unexpected inactive booking, and direct tool deduplication. Three model invocations are simulated, not API calls. The Friday booking is not completed.

## Repository layout

- `machine.py`: reduced synchronous reference implementation.
- `tests/`: executable regression tests.
- `examples/`: synthetic trace excerpts.
- `docs/architecture.md`: guarantees and limitations.
- `.github/workflows/tests.yml`: CI configuration (not yet run on GitHub).

## Limits

No real bookings, refunds, LLMs, or production measurements. State and keys are in memory. The example is single-threaded and uses fixed fixture identifiers. No durable persistence, crash recovery, timeout scheduling, complete booking workflow or distributed exactly-once guarantees are implemented. The control experiment reproduces the duplicate side effect, not the full five-agent loop. See the architecture notes before adapting this code.

License: not selected; author should choose a license before public reuse.##
 📖 Featured Article

### [Stop Letting LLM Agents Own Your Control Flow](https://medium.com/@tmucb.all/stop-letting-llm-agents-own-your-control-flow-42adfa4f15f2)

**Probabilistic interpretation does not require probabilistic
ownership of control flow.**

This repository accompanies my Medium article exploring how
explicit state machines, business guards, and idempotency
enforcement can improve the reliability of conversational AI
workflows.

The article covers:

- Multi-agent orchestration failure patterns.
- Application-owned control flow.
- Deterministic state transitions.
- Business guards and idempotency enforcement.
- Synthetic before-and-after execution traces.
- Nine reproducible regression tests.

The reference implementation requires no live LLM,
API key, or payment provider.

👉 [Read the full article on Medium](https://medium.com/@tmucb.all/stop-letting-llm-agents-own-your-control-flow-42adfa4f15f2)
