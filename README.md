<h1 align="center">
  imini API Integration Skill
</h1>

<p align="center">
  <em>🚀 The official skill for imini open platform — for AI agents including Claude Code, Codex, Cursor, and OpenClaw via the open <a href="https://github.com/vercel-labs/skills">skills</a> ecosystem</em>
</p>

<p align="center">
  <a href="./README_CN.md">中文文档</a> · English · <a href="./INSTALL.md">Install</a>
</p>

<p align="center">
  <a href="https://opensource.org/licenses/MIT"><img alt="License" src="https://img.shields.io/badge/License-MIT-blue.svg" /></a>
  <a href="https://github.com/vercel-labs/skills"><img alt="Agents" src="https://img.shields.io/badge/Agents-compatible-blueviolet.svg" /></a>
  <a href="https://claude.com/claude-code"><img alt="Claude Code" src="https://img.shields.io/badge/Claude_Code-supported-8A3FFC.svg" /></a>
  <a href="#"><img alt="Codex" src="https://img.shields.io/badge/Codex-supported-10A37F.svg" /></a>
  <a href="#"><img alt="Cursor" src="https://img.shields.io/badge/Cursor-supported-000000.svg" /></a>
  <a href="https://docs.imini.ai"><img alt="Models" src="https://img.shields.io/badge/Models-dynamic-green.svg" /></a>
  <a href="https://imini.ai"><img alt="Platform" src="https://img.shields.io/badge/Platform-imini.ai-0070F3.svg" /></a>
</p>

## ✨ What is This?

A cross-agent skill that **automatically** picks the right imini model for your image or video generation task, estimates credit cost, and runs bundled generation scripts or generates **async** integration code (submit + poll + result extraction) in your preferred language.

Designed for AI agents including Claude Code, Codex, Cursor, and OpenClaw. See [INSTALL.md](./INSTALL.md) for installation options.

## 🎯 Key Features

- 🧠 **Smart Model Selection** — describe what you want to generate; the skill picks the right imini model
- 🔄 **Dynamic Model Catalog** — fetch model and pricing information from `docs.imini.ai/llms.txt`; check the selected model's OpenAPI Spec for parameters
- ⚡ **Complete Async Flow** — submit function + polling loop + result extraction + timeout, not just a POST call
- 💻 **Multi-Language Output** — Python (sync + async), Node.js, TypeScript, cURL
- 💰 **Cost Estimation** — credit estimate before you run
- 🛡️ **Built-in Error Handling** — backoff for transient query rate limits / 5xx, structured errors; no blind submission retries
- 🎨 **On-Demand Context** — script-based catalog parsing keeps your conversation small

## 🤖 Supported Models

### 🖼️ Image Models

| Model ID | Underlying | Strengths |
|---|---|---|
| `google/nano-banana` | Gemini 2.5 Flash Image | 🏃 Fast image generation; check current Spec for resolutions |
| `google/nano-banana-pro` | Gemini 3 Pro Image | 🎯 High-resolution images, asset / style refs; check Spec for combinations |
| `google/nano-banana-2` | Gemini 3.1 Flash Image | 🎚️ Multiple resolution tiers and references; check Spec for limits |
| `openai/gpt-image-2` | OpenAI gpt-image-2 | 🎛️ Image generation/editing; check Spec for quality-resolution combinations |
| `mj-v8.2-imagine` | Midjourney V8.2 | Fast / Fast HD with up to five reference images |
| `mj-v9-imagine` | Midjourney V9 | Up to one reference image at 1K / 2K, text-to-image at 4K |

### 🎬 Video Models

| Model ID | Underlying | Strengths |
|---|---|---|
| `kling/kling-v3` | Kling 3.0 | 🎞️ Text/image to video, first-last-frame; no multiple asset image references |
| `kling/kling-v3-omni` | Kling 3.0 Omni | 🎥 Adds **reference-video** input on top of v3, up to 1080P |
| `doubao/seedance-2.0` | Seedance 2.0 | 🧬 Multimodal reference (image + video + audio); check Spec for resolutions |
| `doubao/seedance-2.0-fast` | Seedance 2.0 Fast | 💸 Multimodal video generation; check this variant's Spec and pricing |
| `dashscope/happyhorse-1.0` | HappyHorse 1.0 | ✂️ Text/image/reference-to-video AND **video editing** in one model |

> 📡 These are selected examples. Full catalog: https://docs.imini.ai/llms.txt — cached for 24 hours by the bundled script; use `--refresh-cache` to refresh. New protocol capabilities may still require a skill update.

## 🚀 Quick Start

### Installation

See [INSTALL.md](./INSTALL.md) for all four supported paths. The fastest is the cross-agent one-liner:

```bash
npx skills add imini-ai/imini-api-integration-skill
```

This installs for compatible agents including Claude Code, Codex, Cursor, and OpenClaw — `npx skills` auto-detects which one you have and installs the skill into its conventional skills directory.

Or if you're a Claude Code user and prefer the native plugin flow:

```
/plugin marketplace add imini-ai/imini-api-integration-skill
/plugin install imini@imini
```

### Verify

Two paths — each works for a different use case:

**Path A · 🏃 One-shot generation (NEW)** — Just say:

```
"Generate a test image with imini, nano-banana"
"Make a 5-second 1080p video with kling-v3 of a drone over mountains"
```

The agent runs the **bundled Python script** directly — no codegen, no per-session boilerplate. Results are saved to your cwd after generation completes; timing depends on the model and task.

**Path B · 🛠️ Integration code** — When you want imini *in your project*:

```
"How do I generate a 4K image with imini's google/nano-banana-pro from my Django app?"
"Write TypeScript that batches 100 imini image jobs with concurrency=10"
```

The agent generates a complete async submit/poll snippet in your language of choice.

### Basic Usage

The skill auto-routes based on intent:

| You say | Path | What happens |
|---|---|---|
| "Generate / make / draw …" | **A** | Run `scripts/generate_image.py` or `generate_video.py` |
| "Add imini to / write code for my project" | **B** | Codegen in your chosen language |
| Ambiguous | Agent asks which |

Either way, the skill will:

1. ✅ Detect environment (Python 3.8+ for Path A; Node 18+ / Python / cURL for Path B)
2. ✅ Read `$IMINI_API_KEY` from your shell for actual generation — never asks you to paste it
3. ✅ Pull the live model catalog from `docs.imini.ai/llms.txt` (24h cache)
4. ✅ Recommend model + cost estimate; obtain authorization for paid generation, not for code-only or preview requests
5. ✅ Run a script (A) or generate code (B) with proper async handling, jitter, 429 backoff, structured errors, multi-output iteration

## 💡 Usage Examples

### Example 1 · 🎨 Text-to-Image, 4K quality in Python

**You**: *"I want to generate a 4K cinematic image from a prompt using imini's best image model, in Python."*

**Agent** (with this skill):

- Picks `google/nano-banana-pro` — supports 4K and style references
- Estimates: **from current pricing for the selected 4K tier**
- Generates Python with `IMINI_API_KEY` env var, submit function, polling loop with exponential backoff, and result extraction

### Example 2 · 🎥 Reference-video to 1080P video in Node.js

**You**: *"Generate a 10-second 1080P video guided by a reference video, using imini in Node.js."*

**Agent**:

- Picks `kling/kling-v3-omni` — supports reference-video input; verify the current 1080P combination
- Estimates: **current credits/s for the 1080P reference-video tier × 10 s**
- 💡 Tip: ask the skill to compare other compatible models at the same settings before choosing

### Example 3 · ⚡ Batch generation with concurrency control

**You**: *"Write code to generate 100 images with imini, cap concurrency at 10; do not run it yet."*

**Agent**:

- Generates async Python with a stdlib executor + a semaphore
- Polling loop with rate-limit retry built in
- Logs `task_id` and estimated credit cost per submission

## 🛠️ Advanced Features

### 🔍 Catalog Script

Run these commands from the repository root; after installation, use the scripts in the installed Skill directory. Replace `https://example.com/ref.mp4` with your public video URL; local video paths are not supported.

Direct use of the parser:

```bash
# List everything
python3 skills/imini-generate/scripts/fetch_imini_catalog.py

# Filter by type
python3 skills/imini-generate/scripts/fetch_imini_catalog.py --type video

# One specific model (with pricing)
python3 skills/imini-generate/scripts/fetch_imini_catalog.py --model google/nano-banana-pro

# JSON for tooling
python3 skills/imini-generate/scripts/fetch_imini_catalog.py --json
```

The Path A generate scripts have a built-in `--list-models` subcommand that wraps the same logic.

### 🛡️ --print-request debugging mode

Path A scripts support `--print-request` — **no API call, no key needed** — to preview the exact JSON body that would be POST'd:

```bash
python3 skills/imini-generate/scripts/generate_image.py \
    --model google/nano-banana-pro \
    --prompt "test" --resolution 4K \
    --print-request

# Output:
# {
#   "model": "google/nano-banana-pro",
#   "prompt": "test",
#   "resolution": "4K"
# }
```

base64-encoded local images in reference fields are auto-truncated in the preview so the output stays readable.

### ⏱️ --async + poll resume

Long-running video tasks can be fire-and-forget with `--async`. Return the task_id immediately, close your laptop, resume later from any session with `poll_video_task.py`:

```bash
TASK_ID=$(python3 skills/imini-generate/scripts/generate_video.py \
    --model doubao/seedance-2.0 \
    --prompt "..." --duration 15 --reference-video https://example.com/ref.mp4 \
    --async)

# Later...
python3 skills/imini-generate/scripts/poll_video_task.py --task-id "$TASK_ID" --output ./out.mp4
```

### 🔄 Version and Updates

`skills/imini-generate/VERSION` identifies the installed version. Check manually:

```bash
python3 skills/imini-generate/scripts/check_update.py --check-update
```

This only checks versions; it does not update installed files or submit generation tasks. See [update instructions](skills/imini-generate/references/updates.md).

### 📦 Zero External Dependencies

All bundled scripts use only the Python 3.8+ standard library (`urllib` / `json` / `argparse` / `base64` / `mimetypes` / `pathlib`). **No `pip install` required.**

## 📚 Documentation Structure

```
imini-api-integration-skill/
├── .claude-plugin/
│   ├── marketplace.json             # Claude Code marketplace catalog
│   └── plugin.json                  # Claude Code plugin manifest
├── .codex-plugin/plugin.json        # Codex Agent-readable manifest
├── .cursor-plugin/plugin.json       # Cursor manifest
├── skills/
│   └── imini-generate/             # the skill — installed at ~/.<agent>/skills/imini-generate/
│       ├── VERSION                  # Installed version
│       ├── SKILL.md                 # Workflow entry point (Path A: run script / Path B: codegen)
│       ├── references/              # Load per scenario
│       │   ├── workflow.md            # Async task state machine + polling strategy
│       │   ├── model_selection.md     # Capability decision tree
│       │   ├── integration_examples.md  # Python (sync+async) / Node.js / TypeScript / cURL templates
│       │   ├── prompting.md           # Prompts and reference assets
│       │   ├── updates.md             # Version checks and updates
│       │   └── errors.md              # Timeout table + error codes + retry policy
│       └── scripts/                 # Path A (one-shot generation) + catalog fetcher
│           ├── _version.py           # Shared version reader
│           ├── check_update.py       # Manual update check
│           ├── _imini_common.py      # Shared submit/poll/media encoding/download/error core
│           ├── generate_image.py     # CLI: image generation
│           ├── generate_video.py     # CLI: video generation
│           ├── poll_image_task.py    # CLI: resume an image task_id
│           ├── poll_video_task.py    # CLI: resume a video task_id
│           └── fetch_imini_catalog.py  # Live catalog fetcher / parser (stdlib-only)
├── setup                            # Universal bash installer
├── INSTALL.md
├── README.md, README_CN.md
├── VERSION
└── LICENSE
```

## 🔑 API Key

Get your imini API key (one key works for every model):

🔗 https://imini.ai/api-keys

> 🛡️ **Security**: the skill always generates code that reads the key from the `IMINI_API_KEY` environment variable — never hard-coded.

## 🎨 Supported Output Languages

- 🐍 **Python** — sync (`urllib`) and async (stdlib executor + semaphore)
- 📜 **Node.js** — native `fetch`
- 📘 **TypeScript** — native `fetch` with types
- 🔧 **cURL** — two-step submit + poll script

## 🌟 Why Use This Skill?

<table>
<tr>
<td width="50%" valign="top">

### 😵 Before (Manual Integration)

```
1. Compare image / video models on imini docs
2. Learn the async task pattern
3. Write submit + polling loop boilerplate
4. Handle 429 / 5xx retry logic
5. Wire up timeouts + concurrency
6. Calculate credit budget
```

</td>
<td width="50%" valign="top">

### 🎉 After (With This Skill)

```
1. Ask your AI agent naturally
2. Generate a file or get async integration code
```

</td>
</tr>
</table>

## ✅ Requirements

- 🐍 Python 3.8+ — for the catalog script (stdlib only, no `pip install`)
- 🤖 An AI agent with Skill loading and the required tool execution capabilities — [Claude Code](https://claude.com/claude-code), Codex, Cursor, OpenCode, OpenClaw, Hermes, or [other compatible agents](https://github.com/vercel-labs/skills#supported-agents)
- (Generated code only) Node.js 18+ if you choose the JavaScript/TypeScript templates (native `fetch`)

## 🔗 Links

- 🌐 **imini platform**: https://imini.ai
- 📖 **API docs**: https://docs.imini.ai
- 💰 **Pricing**: https://docs.imini.ai/en/guide/pricing
- 📰 **Changelog**: https://docs.imini.ai/en/changelog

## 💬 Support

- 📧 **Email**: support@imini.com

## 📝 License

Licensed under the [MIT License](./LICENSE).

---

<div align="center">

**⭐ Star this repo if you find it useful!**

[Get Started](#-quick-start) · [View Examples](#-usage-examples) · [Read Docs](#-documentation-structure)

Made with ❤️ for developers who build with imini

</div>
