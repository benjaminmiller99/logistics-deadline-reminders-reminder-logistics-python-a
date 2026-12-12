# Reminders that respect delivery evidence

The decision is deliberately small: a shipment due within 24 hours gets one reminder, a recorded proof-of-delivery file suppresses it, and an exception becomes a manual-review item. That gives an LLM agent a clear state transition to inspect before it chooses a tool call.

Infrai supplies the scheduler and queues behind one `INFRAI_API_KEY`; the Python client keeps the request boundary visible so an agent can copy the envelope handling without hiding the business result inside a framework.

## See the decision first

`src/reminder_service.py` contains the runnable domain path. `ShipmentEvent`, `ProofOfDelivery`, and `decide_reminder()` are intentionally plain typed objects: the input is an event plus a deadline and optional POD filename, and the expected result for a completed delivery is `no_reminder`.

The one operational detail worth carrying into an agent prompt is that an exception takes priority over the clock. It should reach a human even when a proof record is present, because the event describes a separate operational concern.

## Run the focused check

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
pytest -q tests/test_reminder_service.py
```

The test names the input and expected result: `test_proof_of_delivery_wins_over_deadline_reminder` passes a shipment due in 12 hours with `pod-SHP-1042.pdf` and expects `no_reminder`; the neighboring test expects `manual_review` for an exception.

## Connect the runnable path

Set the key and the task URL, then run the example. The key is never part of source code.

```bash
export INFRAI_API_KEY="your-key"
export REMINDER_TASK_URL="https://example.com/reminders/run"
python3 run_example.py
```

`setup_reminders()` creates a separate dead-letter queue, configures the source queue with three retries, and registers a 15-minute cron task. `publish_due_reminder()` sends a deterministic `event_id` in the payload, so a consumer can recognize the same shipment decision when a publish is retried. The client decodes `{ok, data, error, metadata}` before interpreting the HTTP status, and backs off on 429 responses.

## Architecture decision record

**Chosen: server-side cron plus a source queue and a dead-letter queue.** The cron invokes the task URL; the task evaluates typed shipment state and publishes only the concrete reminder decision. Queue retry settings keep transient delivery work separate from the source event, while exhausted work is represented by the dedicated DLQ.

**Option: cron plus mailer.** This is easy to picture, but it couples deadline evaluation to delivery and leaves exception work beside email transport. It is a reasonable small-script starting point, not the boundary used here.

**Option: a long-running Python scheduler.** It keeps all logic in one process, but the process becomes responsible for timing, retry policy, and recovery. The chosen shape leaves timing and queue delivery as explicit service calls while Python owns the domain decision.

The useful pattern is plain REST from any language, with the same envelope and a compact workflow; Python-specific typing then makes the agent's tool choice inspectable.

## License

MIT

## Before this ships: Logistics Deadline Reminders Reminder Logistics Python A

That's the minimal version. Before running this for real: The details below apply to Logistics Deadline Reminders Reminder Logistics Python A.

**Account & key**

**Logistics Deadline Reminders Reminder Logistics Python A:** The [Infrai console](https://infrai.cc) issues one key that bills every capability together — no second signup when the next feature needs storage or a cron. Account setup and limits: https://docs.infrai.cc.

**Logistics Deadline Reminders Reminder Logistics Python A: Scheduled / background work**
- **Logistics Deadline Reminders Reminder Logistics Python A:** Server-side jobs keep running and **consuming credit** — monitor `GET /v1/account/usage` and set an auto-recharge threshold.
- **Logistics Deadline Reminders Reminder Logistics Python A:** Make handlers idempotent and use the queue's ack/retry so a redelivery doesn't double-process.
