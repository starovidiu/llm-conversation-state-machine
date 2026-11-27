# Stop Letting LLM Agents Own Your Control Flow
*What replacing model-directed conversational orchestration with explicit state transitions changes — and what it does not.*
A customer wants to cancel a Thursday appointment and book Friday instead. Two intents. One sentence. A perfectly reasonable request.
In a synthetic reconstruction of a five-agent booking assistant, that request produces two refunds for the same cancellation and a conversation that keeps circling back to the unresolved booking intent.
Each individual decision can sound reasonable. The combined result is considerably less reasonable.
The problem is not how well the agents understand English. It is who decides what the application is allowed to do next.
**Evidence note:** The scenario and before/after traces are synthetic reconstructions based on observed failure patterns, not production logs or measured production outcomes. The companion regression suite uses a reduced in-memory implementation and stubbed model responses.
## Five agents seemed like the right architecture
Consider a booking-support assistant for a service business. The reconstructed architecture divides the workflow among a Router, Intake, Validator, Responder and Escalation agent. Each has its own prompt and can hand off to any other.
The decomposition is defensible. Each component has a responsibility, a relatively small prompt and a failure you can name out loud. You can modify the validator without opening the responder.
Separation of concerns, applied to text.
Where the metaphor stops working is control flow. A mechanism for passing messages does not, by itself, establish who owns the sequence of operations or who can authorize a financial side effect.
The booking conversation already has a recognizable shape. Gather the information, check it, confirm the operation and execute it. We had modeled a fixed process as a team negotiating over it.
## Two intents, two interpretations, two refunds
In the reconstructed scenario, the customer writes, “Cancel my Thursday appointment and book me Friday instead.” Router sends the message to Intake, which extracts both intents and writes them into the shared conversation as free text.
Validator interprets the cancellation as pending confirmation. Responder interprets the same text as already confirmed and invokes the cancellation tool.
The distinction between those interpretations determines whether money moves.
The unresolved booking intent sends the conversation through the same delegation path again. Responder invokes the tool a second time. The tool does not enforce idempotency, so the second invocation issues another simulated refund.
From the inside, the loop looks like progress.
The following is a shortened synthetic trace, not a production log:
```text
turn=1 Router    -> Intake
turn=1 Intake    -> cancel(Thu), book(Fri)
turn=1 Validator -> cancellation pending
turn=1 Responder -> cancellation confirmed
turn=1 Tool      -> refund issued

turn=2 Router    -> unresolved intent
turn=2 Intake    -> cancel(Thu), book(Fri)
turn=2 Validator -> cancellation pending
turn=2 Responder -> cancellation confirmed
turn=2 Tool      -> refund issued again
```
The reconstruction models nine turns, fourteen LLM calls and a duplicate refund. Those are scenario parameters, not measured production statistics. The full multi-agent loop is not executed by the companion tests.
The architectural failure does not depend on the numbers. A consequential operation was authorized by an interpretation of free-text state, and the tool lacked independent protection against repetition.
## The missing component was an owner of control flow
The problem is not the number of agents. It is giving them authority over decisions the application can already specify.
**Probabilistic interpretation does not require probabilistic ownership of control flow.**
For a workflow like this, the model has two particularly useful jobs: interpreting user input into structure and turning structure into language. Recognizing a cancellation request is not the same as authorizing a refund.
A schema establishes whether extracted information has the expected shape. It does not establish that the information is true, that the customer owns the booking or that the cancellation is permitted. Business rules still have work to do.
The state machine determines which events are eligible to move the workflow forward. Guards evaluate business conditions. The action handler controls consequential operations. None of this prevents the interpreter from being wrong; it limits the authority of that interpretation.
## Five responsibilities, one workflow owner
The agent responsibilities do not need to disappear. The router can become explicit transition logic. Intake can become a schema-validated extraction operation. Validation can become application-owned guards. Response generation can remain a model call inside a named state. Escalation can become a defined destination rather than another delegation decision.
The reference implementation in the companion repository covers only the cancellation path and the next booking step. It does not implement a complete booking assistant or a human escalation service.
Here is its synthetic happy-path trace:
```text
AWAIT_INPUT --USER_MESSAGE--> CONFIRM_CANCEL
CONFIRM_CANCEL --USER_YES--> EXECUTE_CANCEL
EXECUTE_CANCEL --CANCEL_OK--> BOOK_NEW
```
The first operation interprets the two intents. A second simulated model invocation drafts the confirmation. Only after the user confirms does the application enter the cancellation state. The cancellation action uses a stable fixture operation key, `conv42:cancel:1`. A third simulated invocation represents asking for a preferred Friday time.
The Friday appointment has not been booked. The workflow has reached the next information-collection step. Progress and completion are different things.
## A state machine is not an idempotency mechanism
Three safeguards matter here. Transition authorization rejects confirmation events in states where they do not belong. A business guard checks whether the booking is active. The cancellation tool independently checks whether the same logical operation has already executed.
These are complementary protections, not interchangeable ones. A state machine alone cannot prevent duplicate external effects after a crash. A guard alone may race with another worker. An idempotency key alone does nothing unless the receiving operation enforces it.
In the reduced example, a stale-state retry against the same in-memory booking store recognizes an already-applied cancellation and continues to BOOK_NEW. If the booking is inactive without evidence of that operation, the machine moves to HOLD instead.
Production implementations need durable operation identifiers and results, appropriate transactional boundaries, provider-side idempotency where available, and reconciliation of uncertain external outcomes. The example does not implement these distributed guarantees.
## A regression test for the failure, not the conversation
The companion Python suite uses a reduced synchronous state machine, an in-memory booking store and a stubbed interpreter. No model API, payment provider or API key is required.
The interpreter returns a fixed synthetic fixture. We are testing control flow and side-effect protection, not the model's ability to understand Thursdays.
The control experiment is especially useful. Disable the business guard and idempotency enforcement, then simulate a retry from an earlier workflow state:
```python
def test_without_safeguards_duplicates():
    b = Bookings()
    run(b, guard=False, idempotency=False)
    retry = Machine(b, state="CONFIRM_CANCEL",
                    guard=False, idempotency=False)
    retry.send("USER_YES")
    assert b.refunds == ["B-1042", "B-1042"]
```
This excerpt uses the helper and classes defined in the companion repository. The duplicate side effect returns when the safeguards are removed.
The full suite also checks the expected transition path, stale-state recovery, rejection of duplicate confirmation, independent business-guard and idempotency behavior, repeatable fresh fixtures, unexpected inactive bookings and direct tool deduplication.
Run it from the repository root:
```bash
pip install -r requirements.txt
python -m pytest -v
```
All nine tests passed locally on the supplied reference implementation. These are executable checks of the reduced model, not production reliability results. They reproduce the duplicate-refund mechanism, not the entire nine-turn delegation loop.
## Replay is not another model call
An explicit transition function makes it possible to test decisions without asking a model to make them again. But a deterministic transition rule is not the same thing as deterministic execution of an entire application.
Historical replay requires the relevant initial state, recorded decision inputs, business-state observations and the applicable version of the transition rules. It should reconstruct the path without repeating external side effects.
Calling the model again is a fresh evaluation. Calling the payment provider again is something else entirely.
The repository demonstrates repeatability from fresh equivalent fixtures and a simulated retry against an existing store. It does not implement a durable historical replay engine.
For a production workflow, persist authoritative conversation state and record events, guard outcomes, accepted transitions, model outputs and operation results. An event log should answer why an action was authorized, not merely record the sentence that preceded it.
## Evals belong to individual responsibilities
An incorrect extraction and an unauthorized transition can both produce a failed conversation. They are not the same failure.
Extraction accuracy belongs to intake. Policy correctness belongs to guards. Drafting quality belongs to generation. Transition correctness and side-effect protection can be tested independently of model quality.
End-to-end evaluations still matter because individually correct components can interact badly. But an aggregate score should not be the only measurement. Otherwise the first task after a failed evaluation is working out what the evaluation was actually testing.
That is a particularly effective way to lose an afternoon.
## What the numbers do not prove
The reconstructed delegation scenario contains fourteen LLM invocations. The reduced replacement counts three simulated invocations on the path to the next booking step.
This illustrates where model-directed orchestration can introduce extra calls. It is not a measured reduction in inference cost, latency or production incidents. The paths are not equivalent benchmarks, and no token consumption or model pricing was measured.
What the tests establish is narrower: under the modeled conditions, the workflow and operation safeguards constrain the duplicate-refund failure. That is a useful engineering property without a percentage sign attached to it.
## What explicit control flow costs
New intents cost design work. Supporting one can require new states, edges, guards and regression tests. With prompt-directed routing, adding an intent can look like a paragraph in a prompt and a prayer.
Coarse states can make replies stiff; finer states increase the size of the graph. A fixed workflow may also be less accommodating when the user wants to explore a direction the application did not anticipate.
Explicit control flow does not make complexity disappear. It makes more of it visible and gives the engineering team an artifact to maintain.
## When agents are still appropriate
The distinction is not between applications that use agents and applications that use state machines. It is between decisions the application can specify in advance and decisions it must discover during execution.
Research and coding tasks often have uncertain execution paths. The next useful operation depends on what a tool just returned. Agentic planning can be appropriate there, and multiple agents can be useful when responsibilities benefit from specialization or independent execution.
Even those systems can use explicit lifecycle states, execution budgets and application-owned authorization boundaries.
The decision to use an agent should follow from the uncertainty of the task. It should not follow from the fact that the user types sentences.
## This week, draw the transitions
Take one conversational workflow in your current system. Draw its states and label the events that move it forward, the guards that authorize those transitions and the paths that stop automatic execution.
For every arrow, identify which component owns the decision and whether that decision genuinely requires model judgment.
If the application already knows the rules, giving the model authority over them is not additional intelligence. It is additional uncertainty.
