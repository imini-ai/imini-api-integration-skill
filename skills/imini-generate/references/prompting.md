# Prompts, references, and delivery

Use the relevant section when composing a generation prompt or translating a
creative brief into inputs. This is not a requirement to rewrite every prompt.
Preserve exact prompts, quoted text, language, supplied facts, and explicit model
choices. Add creative detail only within the brief; ask about consequential
ambiguity instead of inventing a product claim, logo, or identity.

## Image generation

Describe the subject and intended output first, followed by the composition,
lighting/materials, and text or layout constraints that actually matter.
Keep exact visible copy in quotation marks and preserve its spelling. For a
poster or ad, specify the intended crop and any negative space for later layout.
Do not turn requested picture content into unsupported API flags.

Example brief: "A square studio photo of a blue glass bottle, no text."

Prompt: "A square studio product photograph of a blue glass bottle centered on
a light gray surface. Soft side lighting reveals the glass texture, with a clean
shadow and generous space around the bottle. No added lettering or labels."

This is an original scene, not a substitute for editing a real supplied product.
For real packaging, use the reference-editing path below.

## Image editing and product fidelity

- Use the supplied image as an asset reference when supported. Describe what
  changes and what stays fixed: shape, label, colors, face, pose, camera angle,
  or layout, as relevant to the request.
- Keep asset references (identity/content) distinct from style references. Use
  `--style-reference` only if the selected Spec supports that role.
- For multiple images, describe the intended role of each in the prompt, but
  do not invent provider-specific image tags. Follow documented ordering rules.
- Mask-based edits need documented mask support; do not fabricate a `mask` key
  or promise pixel-exact localized editing from a general reference prompt.

Example: "Replace only the background with a pale marble counter in a softly
lit kitchen. Keep the bottle's outline, blue glass color, cap, label text, and
camera angle from the reference image. Match the new surface shadow to the
existing light direction. Do not add objects over the bottle."

Treat fidelity as a target to inspect, not a guarantee that a generative model
will preserve every pixel. Do not call an output accurate merely because the API
returned `succeeded`.

## Video motion and duration

For text-to-video, describe the scene, subject action, camera movement, and
ending. For image-to-video, the image establishes appearance; focus the prompt
on motion and on the visual elements that must stay stable.

Example: "Starting from the supplied product image, the camera slowly pushes
toward the bottle over five seconds. The bottle and printed label remain still
and recognizable. Light moves gently across the glass; the background stays
unchanged. Finish on a steady close-up."

Use the supported duration field as well as the prompt. Avoid packing a short
clip with many competing actions. If a requested storyboard does not fit the
model's duration or shot controls, propose a shorter action or separate clips;
do not silently create extra paid tasks. Use `extra_params` for shot controls
only after checking the selected imini Spec.

## Frame and reference roles

| User intent | Router role / CLI | Prompt focus |
|---|---|---|
| Animate this image | `first_frame` / `--start-image` | Motion from the supplied composition. |
| Start here, finish there | `first_frame` + `last_frame` / `--start-image` + `--end-image` | A feasible transition; do not describe two unrelated asset references. |
| Use a video for guidance | Video `asset` / `--reference-video` | Which attributes to borrow, such as motion or style. |
| Change this existing video | Video `edit_source` / `--edit-video` | The requested changes and preserved footage attributes. |

Always verify that the model supports the intended roles together. Ordinary
Kling v3 does not accept multiple asset reference images. If the user supplied
images for identity guidance, do not relabel them as first/last frames just to
bypass that restriction.

Video files must already have public HTTP(S) URLs for these scripts. If the user
provides only a local video, explain the limitation and request an accessible
URL; do not invent an upload endpoint or publish their media elsewhere.

## Sound is a separate decision

Distinguish generated audio, generated background music, and retention of source
audio. "No music" does not necessarily mean "no dialogue" or "discard source
audio". Use supported `--audio` / `--no-audio`, `--bgm` / `--no-bgm`, and editing
sound-retention flags rather than relying only on prompt wording. If the Spec
does not provide the requested control, disclose that before generation.

## Delivery and iteration

1. Return actual saved paths or available URLs, the model/settings used, and any
   task/request ID needed for recovery. Preserve partial outputs on failure.
2. When a viewing tool is available, inspect only the relevant requirements:
   product shape, visible text, requested crop, composition, or video motion.
   Audio verification requires listening or suitable media inspection; a silent
   preview does not prove the file has no audio track.
3. State what was and was not verified. API success does not prove creative
   requirements were met, and unavailable previews are not task failures.
4. If revision is needed, identify the smallest useful change. Additional paid
   attempts must remain within the user's authorized scope and budget; never
   loop on subjective quality or repeatedly retry a policy rejection.
