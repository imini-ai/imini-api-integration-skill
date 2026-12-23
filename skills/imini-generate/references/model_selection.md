# Model selection decision tree

Use this tree to pick the right imini model from the user's stated needs. Respect a user-selected model. Ask only about unresolved choices affecting cost or capability; code generation is not permission to submit paid tasks. The branches below are starting points, not an exhaustive catalog or benchmark ranking.

> **Capability vs. price**: this file is the **capability** map (which model can do what). For **live pricing**, run the catalog script — it parses `Pricing:` from `llms.txt` with a 24-hour cache (`--refresh-cache` refreshes it):
>
> ```bash
> python3 "${SKILL_DIR}/scripts/fetch_imini_catalog.py" --type image
> python3 "${SKILL_DIR}/scripts/fetch_imini_catalog.py" --type video
> python3 "${SKILL_DIR}/scripts/fetch_imini_catalog.py" --model openai/gpt-image-2
> ```
>
> For totals across complex scenarios (Seedance with reference video, etc.), see https://docs.imini.ai/en/guide/pricing.

Fetch the selected model's OpenAPI Spec before building parameters, even when its ID is already known. Use exact published IDs, including bare IDs. For prompt composition and reference roles, load [prompting.md](prompting.md) only when needed.

## Step 1 — image or video?

- Image → Section A
- Video → Section B

## A. Image models

### A.1 Pure text-to-image, low cost is the priority

→ **`google/nano-banana`**
- Check the current Spec for resolution and reference limits
- Compare its current price with other compatible image models

### A.2 Need 4K output, or need style reference (not just content reference)

→ **`google/nano-banana-pro`**
- Check current resolution tiers and reference-image limits
- Supports `reference_type: asset` (content) or `style`

### A.3 Need flexible resolution tiers (including 512), want cost control

→ **`google/nano-banana-2`**
- Check the current Spec for available tiers, including whether 512 is supported
- Compare price at the requested resolution and reference setup

### A.4 Need OpenAI's gpt-image-2 or quality controls

→ **`openai/gpt-image-2`**
- Check supported quality-resolution combinations and reference limits in the current Spec
- Pick this when the user explicitly wants the OpenAI model, or its documented editing controls
- Estimate cost for the actual quality, resolution and image count

### A.5 Need Midjourney image generation

- **`mj-v8.2-imagine`** accepts up to five optional reference images. Use `extra_params.mj_hd: true` for Fast HD. The default is Fast. Omit `mj_profile`.
- **`mj-v9-imagine`** accepts one optional reference image and `extra_params.mj_thinking` at 1K or 2K (default 2K). At 4K, use text input and omit the reference image and Thinking mode.
- For both models, use `--reference-image` for content references and `extra_params.mj_sref` for style image URLs or style codes. Separate multiple style references with spaces.
- Send `--num-images 4` for one group. Quote the group price for the chosen model and resolution. [Midjourney pricing](https://docs.imini.ai/en/guide/pricing#midjourney)

```bash
python3 "${SKILL_DIR}/scripts/generate_image.py" \
  --model mj-v8.2-imagine --prompt "Trail shoe beside a forest stream" \
  --reference-image ./shoe.webp --reference-image ./forest.jpg \
  --num-images 4 --extra-params '{"mj_hd":true}' --print-request

python3 "${SKILL_DIR}/scripts/generate_image.py" \
  --model mj-v9-imagine --prompt "Ceramic vase in soft natural light" \
  --resolution 2K --reference-image ./vase.png \
  --num-images 4 --extra-params '{"mj_thinking":true}' --print-request
```

### Image quick picks

| User need | Recommended |
|---|---|
| Low-cost image candidate | `google/nano-banana` |
| 4K + style reference | `google/nano-banana-pro` |
| 512 thumbnail | `google/nano-banana-2` |
| GPT Image quality controls | `openai/gpt-image-2` |
| Midjourney with multiple reference images | `mj-v8.2-imagine` |
| Midjourney up to 4K | `mj-v9-imagine` |
| Unsure | Compare compatible candidates by the user's priorities |

## B. Video models

### B.1 Reference video input required (video-guided generation)

→ **`kling/kling-v3-omni`** or **`doubao/seedance-2.0`** / **`doubao/seedance-2.0-fast`**
- `kling-v3-omni`: 720P / 1080P, optional audio
- `seedance-2.0`: multimodal references; check current resolutions and reference-duration pricing
- `seedance-2.0-fast`: check the variant's own capabilities and pricing

Compare compatible candidates at the same resolution and reference setup; do not assume a fixed 720P ceiling for Seedance.

### B.2 First-and-last-frame control

→ **`kling/kling-v3`** or a **`doubao/seedance-2.0`** entry whose Spec supports both frames.

Use `first_frame` and `last_frame`; these are distinct from multiple asset references. Compare current resolution and duration support.

### B.3 Multimodal reference (image + video + audio in one request)

→ **`doubao/seedance-2.0`** or **`doubao/seedance-2.0-fast`**
- Also inspect current `wan3.0-video` and other published entries for compatible mixed-media inputs; do not infer support across a whole family

### B.4 Basic text-to-video or image-to-video, 720P/1080P

→ **`kling/kling-v3`**
- Text-to-video, image-to-video, first/last frames; no multiple asset reference images
- 720P / 1080P, optional audio

### B.5 Lower-cost video generation, flexible resolution

→ Compare **`doubao/seedance-2.0-fast`** without reference video against other compatible entries using current prices

### B.6 Motion control — replicate motion from a reference video onto a character

The published `kling/kling-v3-motion-control` entry is not supported by the verified Router alias contract. Do not submit it or the removed `--character-image` / `--motion-video` fields. Check for a currently supported alternative in the catalog and Spec; confirm any change with the user.

### B.7 Single model covering text-to-video, image-to-video, reference-to-video, AND video editing

→ **`dashscope/happyhorse-1.0`**
- Check the Spec for reference counts, prompt reference syntax, resolutions and durations
- Video editing uses `reference_videos[]` with `reference_type: edit_source`, not an ordinary `asset` video
- Check supported `audio_setting`, generated-audio and original-sound controls for the selected mode
- Other documented models may also support editing; compare exact capabilities

### Video quick picks

| User need | Recommended |
|---|---|
| 1080P + reference video | `kling/kling-v3-omni` |
| 1080P + first/last frame | `kling/kling-v3` |
| Multimodal reference (img+video+audio) | `doubao/seedance-2.0` |
| Lower-cost candidate | `doubao/seedance-2.0-fast` |
| Motion control (character + motion) | Verify a currently supported model and Spec first |
| Video editing (modify existing footage) | `dashscope/happyhorse-1.0` |
| One model for many scenarios | `dashscope/happyhorse-1.0` |

## Cost estimation

Pricing is fetched live from `llms.txt`. For any model, run:

```bash
python3 "${SKILL_DIR}/scripts/fetch_imini_catalog.py" --model <model-id>
```

The script prints the `Pricing:` line straight from the catalog with a 24-hour cache; refreshing metadata does not update installed scripts. For Seedance with a reference video and other multi-factor scenarios, see https://docs.imini.ai/en/guide/pricing for the detailed tables.

### Calculate for the actual request

Use the selected model's current pricing and parameter combination: image count and quality/resolution, or video duration, resolution and any billable reference duration/audio. Do not infer a fixed USD-to-credit rate.

Router calls consume general credits, not Agent-only credits, and do not inherit website free-generation promotions. Estimates are not account balance, debit or refund verification.
