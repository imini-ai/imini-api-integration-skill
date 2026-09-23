# Error handling

Non-2xx HTTP responses use an error envelope:

```json
{
  "error": {
    "code": "CONTENT_POLICY_VIOLATION",
    "message": "Prompt contains disallowed content",
    "status": 400,
    "request_id": "req_abc123"
  }
}
```

A task query can return HTTP 200 with `status: failed`, an `error` object, top-level `request_id`, and partial outputs. Prefer that top-level request ID, with `error.request_id` as a fallback. Preserve all usable outputs even on failure.

Always log `request_id` when available — imini support will ask for it.

## HTTP status reference

| Status | Meaning | Retry? |
|---|---|---|
| 200 | HTTP request succeeded; task may still be queued, processing or failed | Inspect the task status |
| 400 | Validation error (bad params, disallowed content) | **No** — surface to user |
| 401 | Invalid / missing API key | **No** — ask user to check key |
| 402 | Insufficient credits | **No** — check account credits |
| 403 | Forbidden / insufficient permission | **No** — surface |
| 413 | Request too large | **No** — reduce payload or use public media URLs |
| 404 | Task not found (task-query only) | **No** — likely invalid `task_id` |
| 429 | Rate limit or quota exceeded | Transient GET limits only; no retry for `QUOTA_EXCEEDED` |
| 5xx | Server error | GET only, with backoff; POST outcome may be unknown |
| Network error | Connection reset / DNS / timeout | GET only, within polling budget; do not blindly repeat POST |

## Common error codes

| Code | When | What to do |
|---|---|---|
| `CONTENT_POLICY_VIOLATION` | Content rejected by policy | Ask user to adjust the content |
| `INVALID_PROMPT` | Invalid or missing prompt | Check the prompt and model Spec |
| `INVALID_PARAMETER` | A body field is out of range or missing | Check against the OpenAPI spec |
| `INSUFFICIENT_CREDITS` | Account balance too low | Top up at https://imini.ai |
| `RATE_LIMITED` | Too many requests in a short window | Back off for GET queries |
| `QUOTA_EXCEEDED` | Account quota exhausted | Check account limits; no automatic retry |
| `TASK_NOT_FOUND` | `task_id` invalid, unavailable or wrong account | Verify task ID and API-key account; do not automatically resubmit |

Error codes may evolve — always fall back to displaying `error.code` + `error.message` verbatim if an unknown code appears.

## Retry policy

**Exponential backoff with jitter for GET queries**:

```
delay = min(cap, base * 1.5^attempt) * (0.8 + 0.4 * random())
```

- `base` = 2s for images, 5s for videos, 5s for 429
- `cap` = 30s
- Transient GET retries share the polling budget; enforce the 5s rate-limit floor after jitter.
- Submit POST exactly once. Persist the returned task ID; reconcile task history or contact support if the outcome is unknown.

**Never retry**:

- 4xx other than transient query rate limits, including quota errors
- Submit POST automatically, including after network errors or 5xx
- A terminal `failed` task as if polling would rerun it; any new generation needs authorization

## Task-level timeout guidance

Keep one **polling budget** after submission until `succeeded` or `failed`. Polling retries share the budget; socket timeouts are not a strict end-to-end deadline, and result downloads have separate timeouts.

The bundled scripts use **flat defaults — no per-resolution / per-duration scaling**:

| Type | Default polling budget |
|---|---|
| Image (any model, any resolution) | **600s (10 min)** |
| Video (any model, any duration, with or without reference video) | **1800s (30 min)** |

Generation time varies with the model and queue; these client defaults do not guarantee completion time or cancel the server task. Override with `--timeout SECONDS` per call if your environment is tighter (e.g. an interactive UI that wants to fail fast) or looser (e.g. long-duration video with a heavy reference video that genuinely needs more headroom).

These two numbers are the **authoritative defaults** — `SKILL.md` and `workflow.md` defer to them. They are also the values of `IMAGE_TIMEOUT_DEFAULT` and `VIDEO_TIMEOUT_DEFAULT` in `scripts/_imini_common.py`; change those constants if you want a different default everywhere.

## Logging checklist

For every submit + poll round, log:

- `model` (e.g. `google/nano-banana-pro`)
- `task_id`
- `request_id` when returned; never log API keys or full Base64 inputs
- Final `status` (`succeeded` / `failed` / timeout)
- Elapsed time from submit to completion
- Estimated credit cost (derived at submit time from the pricing tables)
