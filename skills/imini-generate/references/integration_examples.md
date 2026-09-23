# Integration examples

All examples use the public Router contract. Creating code is not authorization to run paid submissions.
Persist each returned task ID in application storage before polling; examples print IDs only to keep storage choices application-specific.

## Python: reuse the tested transport

Keep the complete installed skill directory, including `VERSION` and `scripts/_version.py`, and set `IMINI_SKILL_DIR` to its absolute path. The example adds its scripts directory to Python's import path; copying `_imini_common.py` alone will not work. When vendoring the skill, preserve this layout and its MIT license. It uses Python 3.8+ stdlib only. Read `errors.md` before replacing transport behavior.

```python
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(os.environ["IMINI_SKILL_DIR"]).expanduser().resolve() / "scripts"))
import _imini_common as imini

def generate_image(payload):
    imini.validate_payload(payload)
    key = os.environ["IMINI_API_KEY"]
    logger = imini.Logger()
    task = imini.submit(imini.IMAGE_SUBMIT, payload, key, logger=logger)
    task_id = task["task_id"]
    print("Persist task_id before polling:", task_id)
    result = imini.poll(imini.IMAGE_QUERY, task_id, key, timeout=600, logger=logger)
    # Returns both succeeded and failed, preserving partial images and structured errors.
    return result

# Example payload only; call generate_image after authorization.
payload = {"model": "google/nano-banana-pro", "prompt": "A studio product photo", "num": 2}
```

For video use `VIDEO_SUBMIT`, `VIDEO_QUERY`, `validate_payload(payload, video=True)`,
a 1800-second polling budget and `start_interval=5`.

### Async applications and bounded concurrency

Run the tested blocking helper in an executor instead of copying a second HTTP implementation:

```python
import asyncio
import functools

async def generate_batch(payloads, max_concurrency=3):
    semaphore = asyncio.Semaphore(max_concurrency)
    loop = asyncio.get_running_loop()
    async def one(payload):
        async with semaphore:
            return await loop.run_in_executor(None, functools.partial(generate_image, payload))
    return await asyncio.gather(*(one(p) for p in payloads), return_exceptions=True)
```

Cancelling an executor future does not cancel its thread or a server task. Applications should persist IDs and handle shutdown explicitly. Do not run a batch without approval for its quantity and estimated spend.

## JavaScript (Node.js 18+)

Save as `imini.mjs`. Importing it makes no requests. API keys are read at request time.

```javascript
import { performance } from "node:perf_hooks";

const base = "https://openapi.imini.ai/imini/router";
export class ApiError extends Error {
  constructor(status, body) {
    super(body?.error?.message ?? `HTTP ${status}`);
    this.status = status;
    this.body = body;
    this.code = body?.error?.code;
    this.requestId = body?.error?.request_id;
  }
}

async function request(path, { method = "GET", body, timeoutMs = 60000 } = {}) {
  const key = process.env.IMINI_API_KEY;
  if (!key) throw new Error("Set IMINI_API_KEY without placing it in source or logs");
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);
  try {
    const response = await fetch(base + path, {
      method,
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
    const text = await response.text();
    let value;
    try { value = JSON.parse(text); }
    catch {
      if (!response.ok) throw new ApiError(response.status, {});
      throw new Error("API returned invalid JSON; check task history if this was a POST");
    }
    if (!response.ok) throw new ApiError(response.status, value);
    if (!value || typeof value !== "object" || Array.isArray(value)) {
      throw new Error("API response must be an object");
    }
    return value;
  } finally {
    clearTimeout(timer);
  }
}

function checkKind(kind) {
  if (!["images", "videos"].includes(kind)) throw new Error("kind must be images or videos");
}

export async function submit(kind, payload) {
  checkKind(kind);
  // Exactly one POST. Never use task_id as an assumed idempotency key.
  const result = await request(`/v1/${kind}/generate`, { method: "POST", body: payload });
  if (typeof result.task_id !== "string" || !result.task_id) {
    throw new Error("Submission outcome unknown: missing task_id; do not automatically resubmit");
  }
  return result;
}

export async function poll(kind, taskId, timeoutMs = kind === "images" ? 600000 : 1800000) {
  checkKind(kind);
  if (!Number.isFinite(timeoutMs) || timeoutMs <= 0) throw new Error("Invalid polling budget");
  const deadline = performance.now() + timeoutMs;
  let interval = kind === "images" ? 2000 : 5000;
  while (performance.now() < deadline) {
    let floor = 0;
    let task;
    try {
      task = await request(`/v1/${kind}/tasks/${encodeURIComponent(taskId)}`, {
        timeoutMs: Math.max(1, Math.min(60000, deadline - performance.now())),
      });
    } catch (error) {
      if (error instanceof ApiError) {
        if (error.code === "QUOTA_EXCEEDED") throw error;
        if (error.status === 429) floor = 5000;
        else if (error.status < 500) throw error;
      } else if (!(error instanceof TypeError) && error.name !== "AbortError") {
        throw error;
      }
      // Only transient GET failures reach this retry path.
    }
    if (task) {
      if (["succeeded", "failed"].includes(task.status)) return task;
      if (!["queued", "processing"].includes(task.status)) {
        throw new Error(`Unexpected status for ${taskId}: ${task.status}`);
      }
    }
    const remaining = deadline - performance.now();
    if (remaining > 0) {
      await new Promise(resolve => setTimeout(resolve,
        Math.min(remaining, Math.max(floor, interval * (0.8 + 0.4 * Math.random())))));
    }
    interval = Math.min(interval * 1.5, 30000);
  }
  throw new Error(`Polling budget exhausted for ${taskId}; resume querying this task, not POST`);
}

export function inspectResult(task) {
  const outputs = [...(task.images ?? []), ...(task.videos ?? [])];
  const requestId = task.request_id ?? task.error?.request_id ?? task.task_id;
  return { outputs, failed: task.status === "failed", error: task.error, requestId };
}
```

Use `inspectResult` even when status is failed. Iterate all outputs and retain their URLs before surfacing the error. A POST transport error/5xx may have created a task: reconcile history or contact support, never blindly call `submit` again.

## TypeScript types

Use the JavaScript implementation's behavior when adding TypeScript annotations; keep HTTP errors separate from task errors:

```typescript
type TaskStatus = "queued" | "processing" | "succeeded" | "failed";
interface TaskError {
  code: string;
  message: string;
  status: number;
  request_id?: string; // May exist on legacy responses; prefer task.request_id.
}
interface Output {
  url: string;
  width?: number;
  height?: number;
  duration?: number;
  cover_url?: string;
}
interface Task {
  task_id: string;
  request_id?: string;
  model?: string;
  status: TaskStatus;
  images?: Output[] | null;
  videos?: Output[] | null;
  error?: TaskError | null;
}
interface HttpErrorBody { error: TaskError & { request_id?: string } }
```

Do not make `images` or `videos` available only in a succeeded union branch: failures can contain partial outputs.

## cURL: explicit submit and recovery query

These commands perform a paid submission when executed. Replace the example prompt and model only after checking the public spec. Do not add `--retry` to POST.

```bash
curl --silent --show-error --max-time 60 \
  -X POST 'https://openapi.imini.ai/imini/router/v1/images/generate' \
  -H "Authorization: Bearer $IMINI_API_KEY" \
  -H 'Content-Type: application/json' \
  --data '{"model":"google/nano-banana-pro","prompt":"A studio product photo","num":1}'
```

Record the returned `task_id`, then query that ID (same account/key):

```bash
curl --silent --show-error --max-time 60 \
  "https://openapi.imini.ai/imini/router/v1/images/tasks/$TASK_ID" \
  -H "Authorization: Bearer $IMINI_API_KEY"
```

For automated polling use the bundled poll CLI or implement the bounded GET loop above. An HTTP-200 response can describe a failed task; inspect its JSON, not just the HTTP status.
