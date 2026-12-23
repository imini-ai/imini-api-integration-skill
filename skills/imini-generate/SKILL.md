---
name: imini-generate
metadata:
  version: "0.6.0"
description: Generate or edit images and videos with imini Open Platform, or write imini API integration code. Use for one-off generation through bundled scripts, model selection and pricing, reference-based generation, and async submit/poll integration in the user's project.
---

# imini Open Platform API Integration

Generate images / videos with imini, OR write integration code for the user's project. Pick the right model, estimate cost, handle async tasks.

## About imini

- **Unified endpoint**: `https://openapi.imini.ai/imini/router`
- **Unified auth**: one Bearer API key works for every model — `Authorization: Bearer $IMINI_API_KEY`
- **Unified async pattern**: every generation call returns a `task_id`; poll the task-query endpoint until `status` is `succeeded` or `failed`. **The four possible values are `queued` / `processing` / `succeeded` / `failed`** — never check for `pending` / `completed` / `running`.
- **Errors**: HTTP errors use `{ error: { code, message, status, request_id } }`; task failures can arrive with HTTP 200 and a top-level `request_id`. A failed task can still contain partial outputs.
- **Catalog**: https://docs.imini.ai/llms.txt — model list with pricing and per-model OpenAPI spec URLs; the scripts cache it for 24 hours

## Step 0 — Route to the right path

Two paths. Pick before doing anything else.

| User says... | Path | What you do |
|---|---|---|
| "Generate / make / draw / create [image \| video] of …" | **A** | Run a bundled script — no codegen |
| "Try imini with this prompt" / "show me what … looks like" | **A** | Same |
| "Add imini to my project / app / backend" | **B** | Generate code templates in user's language |
| "Write a Python/Node/TS function that calls imini" | **B** | Same |
| "Test if imini can do X" | Clarify if ambiguous | Inspect capabilities / preview the request first; a paid test needs authorization |
| User is unclear | Ask: "One-off generation now, or integration code for your project?" | |

The two paths share knowledge about models (`references/model_selection.md`) but **only Path B needs to read `references/integration_examples.md`**. Skipping that file in Path A is the main token-efficiency win.

---

## Path A — One-shot generation (bundled scripts)

The skill ships executable Python scripts that handle submit + poll + transient GET retry + jitter + structured error preservation + result download. You call them; you do not rewrite this logic in throwaway Python every session.

### A1 — Preflight

Resolve `SKILL_DIR` to the absolute directory containing this installed `SKILL.md`, not the user's project directory. Quote script paths and keep generated outputs in the user's working directory.

Before running any script:

1. **Check Python**: `python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3,8) else 1)'` — must succeed. If it fails, tell the user to install Python 3.8+ using their platform's installation method.
2. **Check API key before paid submission or task queries** (not needed for catalog / request preview): `[ -n "$IMINI_API_KEY" ] && echo OK || echo MISSING`. If missing, instruct the user to **set it in their shell** (`export IMINI_API_KEY='sk-...'`) — **do not** ask them to paste the key into the conversation, it would end up in the agent's transcript. Keys are managed at https://imini.ai/api-keys.

### A2 — Pick a model (live catalog and Spec)

If the user has not named a model, run:

```bash
python3 "${SKILL_DIR}/scripts/generate_image.py" --list-models    # for images
python3 "${SKILL_DIR}/scripts/generate_video.py" --list-models    # for videos
```

This pulls the catalog from `https://docs.imini.ai/llms.txt` (with a 24h offline cache) and prints model IDs, capability summaries, pricing, and OpenAPI spec URLs. Use published model IDs (including bare IDs), not inferred provider aliases. Use `--refresh-cache` when freshness matters; a catalog entry alone does not prove runtime support.

For deciding which model fits a stated need, consult `references/model_selection.md`. For exact pricing of complex scenarios (Seedance with reference video etc.), point to https://docs.imini.ai/en/guide/pricing.

For Midjourney V8.2 and V9, quote the price for one four-image group. See the [Midjourney model notes](references/model_selection.md#a5-need-midjourney-image-generation) for reference limits, resolution options, and request examples.

Fetch the selected model's `Spec:` URL before constructing parameters, even if the user named the model. This applies to both paths. Explain incompatible inputs rather than silently dropping references or switching models. Estimates come from the current pricing; they are not confirmed account charges.

### A3 — Run the script

Run paid generation only within the user's authorized model, quantity and budget. For inspection or code-only requests use `--print-request` or generate code without submitting. Use [references/prompting.md](references/prompting.md) when composing a prompt or assigning reference roles.

Image (one image, 4K resolution):

```bash
python3 "${SKILL_DIR}/scripts/generate_image.py" \
    --model google/nano-banana-pro \
    --prompt "a moody cinematic portrait at golden hour" \
    --resolution 4K --aspect-ratio 16:9 \
    --output ./out.png
```

Image with style + asset references:

```bash
python3 "${SKILL_DIR}/scripts/generate_image.py" \
    --model google/nano-banana-pro \
    --prompt "place the product in this style" \
    --style-reference ./mood.jpg \
    --reference-image ./product.png \
    --resolution 2K --aspect-ratio 1:1 \
    --output ./out.png
```

Video (5-second 1080p with audio):

```bash
python3 "${SKILL_DIR}/scripts/generate_video.py" \
    --model kling/kling-v3 \
    --prompt "drone shot over snowy mountains at sunrise" \
    --duration 5 --resolution 1080P --aspect-ratio 16:9 \
    --audio \
    --output ./drone.mp4
```

Video with first + last frame interpolation:

```bash
python3 "${SKILL_DIR}/scripts/generate_video.py" \
    --model kling/kling-v3 \
    --prompt "smooth camera move from sunrise to sunset" \
    --start-image ./first.jpg --end-image ./last.jpg \
    --duration 10 --resolution 720P \
    --output ./interp.mp4
```

Long-running video — fire and walk away:

```bash
# Submit only, returns task_id immediately
TASK_ID=$(python3 "${SKILL_DIR}/scripts/generate_video.py" \
    --model doubao/seedance-2.0 \
    --prompt "..." --duration 15 --resolution 720P \
    --reference-video https://example.com/ref.mp4 \
    --async)
echo "task_id: $TASK_ID"

# Later — resume polling and download
python3 "${SKILL_DIR}/scripts/poll_video_task.py" --task-id "$TASK_ID" --output ./out.mp4
```

Replace example video URLs with publicly accessible HTTP(S) URLs; local video files and video Data URLs are unsupported. Local image/audio files can be encoded as Data URLs within request-size and model limits.

Router payloads use image `num` (1–4), `images[]`, and video `reference_images[]` / `reference_videos[]` / `reference_audios[]`. A video to edit uses `reference_type: edit_source`; it is not an ordinary asset reference. Use `--edit-video` and supported sound-retention controls. `--audio` / `--no-audio` and `--bgm` / `--no-bgm` explicitly control generated sound when supported.

### A4 — Common CLI patterns

Generation scripts support `--print-request`, `--list-models`, `--refresh-cache`, `--extra` and `--extra-params`; these are not poll-script flags. All four scripts support result, logging, API-key and timeout options below:

- `--print-request` — print the JSON body that *would* be sent, then exit. No API key needed. Useful for sanity-checking before committing credits.
- `--no-download` — skip the file download, print result URLs to stdout instead.
- `--quiet` — suppress progress; preserve final paths/URLs and errors.
- `--verbose` — show debug-level polling detail.
- `--api-key KEY` — override `$IMINI_API_KEY` (discouraged; captured by shell history).
- `--timeout SECONDS` — override the polling budget after submission (not an end-to-end deadline including downloads). Defaults are flat: 600s (10 min) for any image, 1800s (30 min) for any video. See `references/errors.md` for the authoritative numbers.
- `--list-models` — fetch and print current models from llms.txt (24h cache).
- `--refresh-cache` — force a live re-fetch of llms.txt.

For fields not surfaced as explicit flags, use the escape hatches:

- `--extra '<json>'` — merges into the request body at root level.
- `--extra-params '<json>'` — merges into `extra_params` (Kling multi-shot, camera_control, negative_prompt, etc.; happyhorse audio_setting).

### A5 — Report results to the user

Scripts print saved paths (or `--no-download` URLs) to stdout and diagnostics to stderr. Surface all usable outputs, the model, available metadata and estimated cost. A failed task can preserve partial outputs while the CLI exits nonzero; retain those outputs and its error/request ID. Do not present estimated cost as a verified debit or refund.

For multi-image results (`--num-images > 1`), iterate the file paths the script saved — do not assume `[0]`.

---

## Path B — Integration code for the user's project

When the user wants imini *embedded in their own codebase*, not a one-off file in their cwd, generate code templates.

### B1 — Get the API key

Code can be written without an API key; require one only when running authenticated requests. Direct them to https://imini.ai/api-keys . **Never hard-code the key into generated code.** All templates must read it from an environment variable (default name: `IMINI_API_KEY`).

### B2 — Clarify intent

Ask only the questions needed to pick a model:

1. Image or video?
2. Input modalities: text only / reference images / first-and-last frame / reference video / multimodal?
3. Resolution and quality (supported values depend on the selected model's Spec)
4. Duration (video only)
5. Programming language they're integrating into (Python / Node / TypeScript / cURL)

### B3 — Pick a model

Use the live catalog the same way as Path A (`scripts/generate_image.py --list-models` or `scripts/fetch_imini_catalog.py`) plus `references/model_selection.md` as the capability decision tree. Present 1–2 candidates with model ID, capability fit, and credit cost. Proceed with code when the request is clear; do not treat code generation as authorization for paid API calls.

### B4 — Fetch the OpenAPI spec

For the chosen model, fetch the YAML at its `Spec:` URL (e.g. `https://docs.imini.ai/en/openapi/images/nano-banana-pro.yaml`). Use whatever HTTP fetch tool your agent has, or fall back to `curl`. The YAML form is clean OpenAPI 3.1.0 and parses deterministically — prefer it over the `.md` form.

### B5 — Generate code

Use the templates in `references/integration_examples.md`. Every generated code bundle MUST include:

1. **Submit function** — POST once to the generation endpoint, persist the returned `task_id` before polling. The Router does not guarantee client-supplied task-ID idempotency; ambiguous POST failures must not be blindly retried.
2. **Polling loop** — GET the task-query endpoint with exponential backoff, ±20% jitter, transient 429 floor of 5s and a polling budget. Branch on `succeeded` and `failed` only — never `completed` / `running`.
3. **Result extraction** — image tasks return `images[]`; video tasks return `videos[]`. Each element has `url` plus `width` / `height` (videos also `duration`). **Always iterate the array — never hardcode `[0]`.** Some models / parameters produce multiple outputs, including partial results on failed tasks.
4. **Structured error preservation** — surface `error.code`, `error.message`, and top-level `request_id` (fall back to `error.request_id`) on task failures so the user can log `request_id` for imini support.

Supported template languages:

- Python (sync, stdlib only — `urllib`)
- Python (async, stdlib executor + semaphore; preserve the shared helper's version-module dependencies)
- Node.js (requires **Node 18+** for native `fetch`)
- TypeScript (requires Node 18+)
- cURL (two-step: submit + poll, with `python3 -c` for JSON parsing)

### B6 — Production tips

- API key via environment variable, never hard-coded.
- Polling start interval: images ~2s, videos ~5s. Exponential backoff ×1.5 capped at 30s, plus ±20% jitter.
- Retry only transient GET failures within the polling budget. On query rate limits, wait ≥5s; `QUOTA_EXCEEDED` requires account action, not a retry loop.
- Timeouts: see `references/errors.md`. A polling timeout is not a task cancellation; resume GET queries for the same task rather than resubmitting.
- Concurrency: use a semaphore or worker pool — don't block on synchronous polling in parallel.
- Cost control: log `task_id` + estimated credit cost per submission; set per-user quotas upstream.

---

## Version and updates

The installed version is in `VERSION`. Run `python3 "${SKILL_DIR}/scripts/check_update.py" --check-update` when the user asks to check for updates; it reports only and does not modify the installation. See [references/updates.md](references/updates.md) for update commands. Do not add version checks to every generation request.

## Reference files

- `references/prompting.md` — prompt composition and reference roles, when needed
- `references/updates.md` — installed version and manual update instructions
- `references/workflow.md` — async task state machine and polling strategy details
- `references/model_selection.md` — capability decision tree (model picking)
- `references/integration_examples.md` — Path B code templates per language
- `references/errors.md` — authoritative timeout table + error codes + retry policy
- `scripts/_imini_common.py` — shared submit/poll/media encoding/download/error logic (used by all bundled scripts)
- `scripts/generate_image.py` — Path A: image generation CLI
- `scripts/generate_video.py` — Path A: video generation CLI
- `scripts/poll_image_task.py` — resume an image task_id
- `scripts/poll_video_task.py` — resume a video task_id
- `scripts/fetch_imini_catalog.py` — original catalog fetcher (`--list-models` in generate scripts wraps the same logic)

## External resources

- Platform: https://imini.ai
- Docs: https://docs.imini.ai
- Pricing: https://docs.imini.ai/en/guide/pricing
- Changelog: https://docs.imini.ai/en/changelog
- Support: support@imini.com
