#!/usr/bin/env python3
"""Submit and (by default) poll an imini video generation task.

Stdlib only (Python 3.8+). No model IDs or per-model field lists are
hardcoded — passing `--list-models` reads from llms.txt (live, with 24h
cache fallback). For any field this CLI doesn't surface explicitly, use
`--extra '<json>'` (root-level merge) or `--extra-params '<json>'`
(merge into `extra_params`, used by Kling for multi-shot / camera
controls etc.).

Example:
    export IMINI_API_KEY='sk-...'
    python3 generate_video.py \\
        --model kling/kling-v3 \\
        --prompt "drone shot over a snowy mountain range at sunrise" \\
        --duration 5 --resolution 1080P --aspect-ratio 16:9 \\
        --output ./drone.mp4
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Any, Dict, List

import _imini_common as imini


def build_payload(args: argparse.Namespace) -> Dict[str, Any]:
    """Translate CLI flags into the JSON body for POST /v1/videos/generate.

    Reference images use the `reference_images: [{url, reference_type}]` shape
    (per kling-v3 / seedance-2.0 specs). first/last frame are encoded as
    reference_type=first_frame / last_frame; other refs default to asset.

    Video editing requires an explicit edit_source; ordinary references use asset.
    """
    payload: Dict[str, Any] = {"model": args.model}

    if args.prompt is not None:
        payload["prompt"] = args.prompt

    if args.resolution:
        payload["resolution"] = args.resolution
    if args.aspect_ratio:
        payload["aspect_ratio"] = args.aspect_ratio
    if args.duration is not None:
        payload["duration"] = args.duration
    if args.audio is not None:
        payload["generate_audio"] = args.audio
    if args.bgm is not None:
        payload["generate_bgm"] = args.bgm

    # Build reference_images list from start/end/asset flags
    references: List[Dict[str, str]] = []
    if args.start_image:
        references.append({"url": imini.as_url(args.start_image), "reference_type": "first_frame"})
    if args.end_image:
        references.append({"url": imini.as_url(args.end_image), "reference_type": "last_frame"})
    for path in (args.reference_image or []):
        references.append({"url": imini.as_url(path), "reference_type": "asset"})
    if references:
        payload["reference_images"] = references

    videos = [{"url": imini.public_url(url), "reference_type": "asset"}
              for url in args.reference_video]
    if args.edit_video:
        source = {"url": imini.public_url(args.edit_video), "reference_type": "edit_source"}
        if args.keep_original_sound is not None:
            source["keep_original_sound"] = args.keep_original_sound
        videos.append(source)
    elif args.keep_original_sound is not None:
        raise imini.IminiError("--keep-original-sound/--discard-original-sound requires --edit-video")
    if videos:
        payload["reference_videos"] = videos
    if args.reference_audio:
        payload["reference_audios"] = [
            {"url": imini.as_url(value, kind="audio"), "reference_type": "asset"}
            for value in args.reference_audio]

    # extra_params (Kling multi-shot, camera_control, etc.; happyhorse audio_setting)
    extra_params = imini.parse_json_arg(args.extra_params, flag_name="--extra-params")
    if args.audio_setting:
        try:
            value = json.loads(args.audio_setting) if args.audio_setting.strip().startswith("{") else args.audio_setting
        except ValueError as e:
            raise imini.IminiError("--audio-setting: invalid JSON") from e
        extra_params.setdefault("audio_setting", value)
    if extra_params:
        payload["extra_params"] = extra_params

    # Root-level escape hatch
    payload.update(imini.parse_json_arg(args.extra, flag_name="--extra"))
    imini.validate_payload(payload, video=True)
    return payload


def cmd_list_models(args: argparse.Namespace) -> int:
    logger = imini.Logger(quiet=args.quiet, verbose=args.verbose)
    content = imini.fetch_catalog(refresh=args.refresh_cache, logger=logger)
    models = imini.parse_models(content, type_filter="video")
    if not models:
        logger.error("No video models found in catalog.")
        return 2
    print(f"Documented video models (catalog from {imini.LLMS_URL}):\n")
    print(imini.format_model_list(models))
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    logger = imini.Logger(quiet=args.quiet, verbose=args.verbose)

    payload = build_payload(args)

    if args.print_request:
        print(imini.preview_payload(payload))
        return 0

    api_key = imini.resolve_api_key(args.api_key, logger=logger)

    logger.info(f"→ Submitting video task ({args.model})...")
    logger.debug(f"endpoint: POST {imini.VIDEO_SUBMIT}")
    logger.debug(f"payload:\n{imini.preview_payload(payload)}")

    submitted = imini.submit(imini.VIDEO_SUBMIT, payload, api_key, logger=logger)
    task_id = submitted.get("task_id")
    if not task_id:
        logger.error(f"Submit response missing task_id: {submitted}")
        return 1

    logger.info(f"  task_id: {task_id}")
    if submitted.get("request_id"):
        logger.debug(f"  request_id: {submitted['request_id']}")

    if args.async_submit:
        print(task_id)
        return 0

    # Polling budget starts after the single submission attempt.
    timeout = args.timeout if args.timeout is not None else imini.VIDEO_TIMEOUT_DEFAULT
    logger.info(f"→ Polling (polling budget {int(timeout)}s, videos can take minutes)...")
    result = imini.poll(
        imini.VIDEO_QUERY,
        task_id,
        api_key,
        start_interval=5.0,
        timeout=timeout,
        logger=logger,
    )

    return imini.save_result(result, task_id, "videos", args.output, args.no_download, logger=logger)


def _read_prompt(value: str) -> str:
    if value == "-":
        return sys.stdin.read()
    return value


def parse_args(argv: List[str]) -> argparse.Namespace:
    p = argparse.ArgumentParser(
        prog="generate_video.py",
        description="Submit an imini video generation task and download the result.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Notes:\n"
            "  * Use --list-models to discover public model IDs and read the spec for\n"
            "    supported combinations. Use --extra '<json>' (root) or\n"
            "    --extra-params '<json>' (Kling's extra_params bag) to override.\n"
            "  * Default polling budget is 30 minutes for all video tasks.\n"
            "    --async lets you walk away and resume with\n"
            "    poll_video_task.py --task-id <id>.\n"
            "  * IMINI_API_KEY must be set in your shell (export IMINI_API_KEY=...).\n"
        ),
    )

    p.add_argument("--list-models", action="store_true",
                   help="Print the current list of video models from llms.txt and exit.")
    p.add_argument("--refresh-cache", action="store_true",
                   help="Force a live re-fetch of llms.txt (otherwise cached for 24h).")

    p.add_argument("--model",
                   help="Model ID, e.g. kling/kling-v3, kling/kling-v3-omni, "
                        "wan3.0-video, doubao/seedance-2.0, "
                        "doubao/seedance-2.0-fast, dashscope/happyhorse-1.0. "
                        "Run --list-models for current list.")
    p.add_argument("--prompt", type=_read_prompt,
                   help="Text prompt. Use '-' to read from stdin. Required outside video editing.")
    p.add_argument("--output", "-o",
                   help="Output file or directory. Default: <task_id>.mp4 in cwd.")

    # Common params
    p.add_argument("--resolution",
                   help="Output resolution; allowed values depend on the selected model spec.")
    p.add_argument("--aspect-ratio",
                   help="Aspect ratio, e.g. 16:9, 9:16, 1:1 (model-dependent).")
    p.add_argument("--duration", type=int, metavar="SECONDS",
                   help="Video duration in seconds (model-dependent; kling: 3-15).")
    for name, dest in (("audio", "audio"), ("bgm", "bgm")):
        group = p.add_mutually_exclusive_group()
        group.add_argument("--" + name, dest=dest, action="store_const", const=True, default=None,
                           help="Enable generation if supported by the selected model.")
        group.add_argument("--no-" + name, dest=dest, action="store_const", const=False,
                           help="Explicitly disable generation.")

    # Reference media
    p.add_argument("--start-image", metavar="PATH_OR_URL",
                   help="First frame (image-to-video / first-last-frame). "
                        "Local paths auto-base64-encoded.")
    p.add_argument("--end-image", metavar="PATH_OR_URL",
                   help="Last frame (kling-v3 first-last-frame interpolation).")
    p.add_argument("--reference-image", action="append", default=[], metavar="PATH_OR_URL",
                   help="Asset reference image (repeatable). "
                        "Sets reference_type=asset on each.")
    p.add_argument("--reference-video", action="append", default=[], metavar="URL",
                   help="Repeatable public HTTP(S) reference video (asset); no local/Base64 videos.")
    p.add_argument("--edit-video", metavar="URL", help="Public original video URL (edit_source).")
    p.add_argument("--reference-audio", action="append", default=[], metavar="PATH_OR_URL",
                   help="Repeatable audio reference for models supporting it.")
    sound = p.add_mutually_exclusive_group()
    sound.add_argument("--keep-original-sound", action="store_const", const=True, default=None,
                       dest="keep_original_sound", help="Keep edit source audio, where supported.")
    sound.add_argument("--discard-original-sound", action="store_const", const=False,
                       dest="keep_original_sound", help="Discard edit source audio, where supported.")

    # Extras
    p.add_argument("--audio-setting", metavar="JSON_OR_STR",
                   help="happyhorse-1.0 audio config. Merged into extra_params.audio_setting.")
    p.add_argument("--extra-params", metavar="JSON",
                   help="JSON object merged into the request body's extra_params. "
                        "Use for Kling multi_shot / multi_prompt / camera_control / "
                        "negative_prompt / cfg_scale / etc.")
    p.add_argument("--extra", metavar="JSON",
                   help="JSON object merged into the request body at the root level "
                        "(escape hatch for fields this CLI doesn't expose).")

    # Behavior
    p.add_argument("--async", dest="async_submit", action="store_true",
                   help="Submit and exit, printing task_id to stdout. "
                        "Resume with poll_video_task.py --task-id <id>.")
    p.add_argument("--no-download", action="store_true",
                   help="Don't download. Print URLs to stdout instead.")
    p.add_argument("--timeout", type=imini.positive_seconds, metavar="SECONDS",
                   help="Polling budget after submit. Default 1800s (30 min) "
                        "for all video models. Override per-call if needed.")
    p.add_argument("--print-request", action="store_true",
                   help="Print the JSON body that would be sent and exit. Doesn't need an API key.")
    p.add_argument("--api-key", metavar="KEY",
                   help="Override $IMINI_API_KEY (DISCOURAGED — captured by shell history).")

    p.add_argument("--quiet", "-q", action="store_true", help="Suppress informational output.")
    p.add_argument("--verbose", "-v", action="store_true", help="Show detailed debug output.")

    return p.parse_args(argv)


def main(argv: List[str]) -> int:
    args = parse_args(argv)

    if not args.list_models and not args.model:
        print("error: --model is required (or use --list-models to see what's available)", file=sys.stderr)
        return 2

    try:
        if args.list_models:
            return cmd_list_models(args)
        return cmd_generate(args)
    except imini.IminiError as e:
        print(f"\n✗ {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
