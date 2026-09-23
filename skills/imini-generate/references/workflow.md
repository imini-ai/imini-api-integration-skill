# Async task workflow

Every imini generation call follows the same pattern: submit a task, receive a `task_id`, then poll the task-query endpoint until the task is `succeeded` or `failed`. There is no synchronous generation endpoint.

## State machine

```
 [submit]  →  task_id + status=queued
                  │
                  ▼
         ┌────────────────────┐
         │  poll (GET /tasks) │
         └────────────────────┘
                  │
       ┌──────────┼──────────┐
       ▼          ▼          ▼
     queued   processing  succeeded / failed
       │          │
       └────┬─────┘
            ▼
       (re-poll after backoff)
```

Statuses returned by the task-query endpoint (exactly these four values):

- `queued` — submitted, waiting in queue
- `processing` — generating
- `succeeded` — result is ready; the payload contains output URL(s)
- `failed` — task failed; an `error` payload is included. Preserve any partial `images[]` / `videos[]` outputs before reporting failure.

> Terminal states are **`succeeded`** and **`failed`**. Do not check for `pending` / `completed` / `running` — those values are never returned.

## Endpoints

| Submit | Query |
|---|---|
| `POST /v1/images/generate` | `GET /v1/images/tasks/{task_id}` |
| `POST /v1/videos/generate` | `GET /v1/videos/tasks/{task_id}` |

Base URL for all endpoints: `https://openapi.imini.ai/imini/router`

## Authentication

Every request includes:

```
Authorization: Bearer <IMINI_API_KEY>
```

A single key works for every model. Get keys at https://imini.ai/api-keys.

## Recommended polling strategy

- **Start interval** — images: 2s; videos: 5s
- **Backoff** — exponential, multiplier 1.5, cap at 30s
- **Polling budget after submission** — images 10 min (600s), videos 30 min (1800s). Flat defaults across all models / resolutions / durations; see `errors.md` for the authoritative numbers
- **Jitter** — add ±20% jitter to the interval to avoid synchronized retries when many tasks are in flight
- **HTTP 429** — bump the next-interval floor to ≥5s after applying jitter (unless the polling budget is exhausted)

## Timeouts and retries

Classify failures:

For GET queries only:

- **Network error / connection reset** — retry with backoff within the polling budget
- **HTTP 429** — transient rate limit: back off at least 5s; `QUOTA_EXCEEDED`: stop and surface the error
- **HTTP 5xx** — retry with backoff within the polling budget
- **HTTP 4xx (except transient 429)** — surface the full `error` object, do not retry

Submit POST exactly once and persist its `task_id` before polling. The Router does not guarantee idempotency for client task IDs. A POST timeout, malformed response or 5xx may leave the submission outcome unknown; check task history before any user-authorized new submission.

A terminal `failed` task does not rerun when queried. Query again only to recover its result details or URLs; a new generation is a separate paid submission requiring authorization. A polling timeout does not cancel a server task: resume querying the same ID.

## Concurrency

For batch workloads:

- Use a semaphore / worker pool to cap concurrent tasks
- Use async polling or a bounded executor; do not create unbounded polling threads
- Log `task_id` + `request_id` for traceability across retries
