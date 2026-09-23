#!/usr/bin/env python3
"""Shared helpers for the bundled imini scripts.

Python 3.8+ stdlib only. No third-party dependencies.

Functions used by generate_image.py / generate_video.py / poll_image_task.py /
poll_video_task.py. Centralizes submit / poll / media encoding / download / error
handling so per-script CLIs stay thin and protocol changes only need to be
made in one place.

Stable Router fields are validated here; model-specific constraints belong to
the selected model's public OpenAPI spec and the API service.
"""
from __future__ import annotations

import base64
import json
import http.client
import mimetypes
import os
import random
import re
import sys
import tempfile
import time
import math
from urllib.parse import urlsplit, quote
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional
from _version import VERSION

# ───────────────────────── constants ─────────────────────────

BASE_URL = "https://openapi.imini.ai/imini/router"
LLMS_URL = "https://docs.imini.ai/llms.txt"
USER_AGENT = f"imini-skill-bundled/{VERSION}"
MAX_REQUEST_BYTES = 32 * 1024 * 1024

# Submit endpoints
IMAGE_SUBMIT = "/v1/images/generate"
VIDEO_SUBMIT = "/v1/videos/generate"

# Query endpoint templates ({} = task_id)
IMAGE_QUERY = "/v1/images/tasks/{}"
VIDEO_QUERY = "/v1/videos/tasks/{}"

# Default polling budgets after submit, independent of download timeouts.
IMAGE_TIMEOUT_DEFAULT = 600   # 10 min
VIDEO_TIMEOUT_DEFAULT = 1800  # 30 min

CACHE_TTL_SECONDS = 24 * 60 * 60  # 24 h


# ───────────────────────── exceptions ─────────────────────────

class IminiError(RuntimeError):
    """Any error originating from imini operations."""


class IminiNetworkError(IminiError):
    """Transport interruption; a POST may already have been accepted."""


class IminiProtocolError(IminiError):
    """Response could not be interpreted as a task object."""


class IminiHTTPError(IminiError):
    """Non-2xx HTTP response from the imini API."""

    def __init__(self, status: int, body: str, request_id: Optional[str] = None):
        self.status = status
        self.body = body
        self.request_id = request_id
        try:
            self.code = json.loads(body).get("error", {}).get("code")
        except (ValueError, AttributeError, TypeError):
            self.code = None
        super().__init__(f"HTTP {status}: {body[:500]}")


# ───────────────────────── logging ─────────────────────────

class Logger:
    """Minimal stderr logger with quiet/verbose modes."""

    def __init__(self, quiet: bool = False, verbose: bool = False):
        self.quiet = quiet
        self.verbose = verbose

    def info(self, msg: str) -> None:
        if not self.quiet:
            print(msg, file=sys.stderr)

    def debug(self, msg: str) -> None:
        if self.verbose:
            print(f"  [debug] {msg}", file=sys.stderr)

    def warn(self, msg: str) -> None:
        print(f"⚠ {msg}", file=sys.stderr)

    def error(self, msg: str) -> None:
        print(f"✗ {msg}", file=sys.stderr)


# ───────────────────────── HTTP core ─────────────────────────

def _http_call(
    url: str,
    *,
    method: str = "GET",
    body: Optional[dict] = None,
    api_key: Optional[str] = None,
    timeout: float = 60,
) -> dict:
    headers = {"User-Agent": USER_AGENT}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    data: Optional[bytes] = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body, ensure_ascii=False).encode("utf-8")
        if len(data) > MAX_REQUEST_BYTES:
            raise IminiError("Request body exceeds 32 MiB; use public media URLs or smaller files.")

    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            try:
                raw = resp.read().decode("utf-8")
                value = json.loads(raw)
            except ValueError as e:
                raise IminiProtocolError("API returned invalid or empty JSON") from e
            if not isinstance(value, dict):
                raise IminiProtocolError("API response must be a JSON object")
            return value
    except urllib.error.HTTPError as e:
        body_text = e.read().decode("utf-8", errors="replace")
        request_id: Optional[str] = None
        try:
            err_obj = json.loads(body_text).get("error", {}) or {}
            request_id = err_obj.get("request_id")
        except Exception:
            pass
        raise IminiHTTPError(e.code, body_text, request_id) from e
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        raise IminiNetworkError(f"Network error: {e}") from e


def _jittered(interval: float) -> float:
    return interval * (0.8 + 0.4 * random.random())


# ───────────────────────── submit ─────────────────────────

def submit(
    endpoint: str,
    payload: dict,
    api_key: str,
    *,
    logger: Logger,
) -> dict:
    """Submit exactly once. This API has no client task-id idempotency guarantee."""
    try:
        result = _http_call(BASE_URL + endpoint, method="POST", body=payload,
                            api_key=api_key, timeout=60)
        if not isinstance(result.get("task_id"), str) or not result["task_id"]:
            raise IminiProtocolError("Submit response missing task_id")
        return result
    except (IminiNetworkError, IminiProtocolError):
        logger.warn("Submission outcome unknown. Do not automatically resubmit: a task may exist. "
                    "Check account task history or contact support.")
        raise
    except IminiHTTPError as e:
        if e.status >= 500:
            logger.warn("Submission outcome may be unknown. No POST retry was made; "
                        "check task history before submitting again.")
        raise


# ───────────────────────── poll ─────────────────────────

def poll(
    query_template: str,
    task_id: str,
    api_key: str,
    *,
    start_interval: float = 2.0,
    cap_interval: float = 30.0,
    timeout: float = IMAGE_TIMEOUT_DEFAULT,
    logger: Logger,
) -> dict:
    """Return either terminal task, including partial outputs on `failed`.

    Backoff: exponential ×1.5 capped at 30s, plus ±20% jitter. HTTP 429 bumps
    the floor to 5s. Transient 5xx responses are logged and retried.
    """
    if not math.isfinite(timeout) or timeout <= 0:
        raise IminiError("Polling timeout must be a finite positive number")
    deadline = time.monotonic() + timeout
    interval = start_interval
    last_status: Optional[str] = None
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", task_id):
        raise IminiError("Invalid task ID; use the exact ID returned by submit")

    while time.monotonic() < deadline:
        retry_floor = 0.0
        try:
            result = _http_call(
                BASE_URL + query_template.format(quote(task_id, safe="")),
                api_key=api_key,
                timeout=min(60, max(0.001, deadline - time.monotonic())),
            )
        except IminiHTTPError as e:
            if e.status == 429 and e.code != "QUOTA_EXCEEDED":
                logger.warn("Poll got HTTP 429, backing off ≥5s")
                interval = max(interval, 5.0)
                retry_floor = 5.0
            elif e.status >= 500:
                logger.warn(f"Poll got HTTP {e.status} (transient), continuing")
            else:
                raise
        except IminiNetworkError:
            logger.warn(f"Query interrupted for {task_id}; retrying GET within polling budget.")
        else:
            status = result.get("status")
            if status != last_status:
                logger.info(f"  status: {status}")
                last_status = status

            if status in ("succeeded", "failed"):
                return result
            if status not in ("queued", "processing"):
                raise IminiProtocolError(f"Task {task_id}: unexpected status {status!r}")

        remaining = deadline - time.monotonic()
        if remaining > 0:
            time.sleep(min(max(retry_floor, _jittered(interval)), remaining))
        interval = min(interval * 1.5, cap_interval)

    raise IminiError(
        f"Task {task_id} did not complete within {timeout}s. "
        f"Last seen status: {last_status}. "
        f"Resume with poll_image_task.py / poll_video_task.py --task-id {task_id}."
    )


# ───────────────────────── file → data URL ─────────────────────────

_EXT_TO_MIME = {
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".webp": "image/webp",
    ".gif": "image/gif",
    ".mp4": "video/mp4",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
}


def as_url(path_or_url: str, *, kind: str = "image") -> str:
    """Return a URL-shaped string suitable for imini's `url` reference field.

    - `http://...` / `https://...` → passed through unchanged.
    - `data:...` → passed through unchanged.
    - Anything else → treated as a local filesystem path, base64-encoded into
      a `data:<mime>;base64,...` URI. MIME is inferred from extension.

    Raises IminiError if the local path doesn't exist.
    """
    if path_or_url.startswith(("http://", "https://")):
        return public_url(path_or_url)
    if path_or_url.startswith("data:"):
        if not path_or_url.startswith(f"data:{kind}/"):
            raise IminiError(f"Expected a data:{kind}/ reference")
        return path_or_url

    p = Path(path_or_url).expanduser().resolve()
    if not p.is_file():
        raise IminiError(f"Reference file not found: {path_or_url}")

    mime, _ = mimetypes.guess_type(str(p))
    if mime is None:
        mime = _EXT_TO_MIME.get(p.suffix.lower(), "application/octet-stream")
    if not mime.startswith(kind + "/"):
        raise IminiError(f"Expected a {kind} file: {p.name}")
    if 4 * ((p.stat().st_size + 2) // 3) > MAX_REQUEST_BYTES:
        raise IminiError("Reference is too large for Base64; use a public URL")

    payload = p.read_bytes()
    b64 = base64.b64encode(payload).decode("ascii")
    return f"data:{mime};base64,{b64}"


def public_url(value: str) -> str:
    try:
        parts = urlsplit(value)
    except ValueError as e:
        raise IminiError("Malformed media URL") from e
    if parts.scheme not in ("http", "https") or not parts.hostname or parts.username or parts.password:
        raise IminiError("Video/media URL must be a public HTTP(S) URL without credentials; "
                         "local video files and video Data URLs are not supported")
    return value


def positive_seconds(value: str) -> float:
    seconds = float(value)
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError("timeout must be a finite positive number")
    return seconds


def validate_payload(payload: dict, *, video: bool = False) -> None:
    """Validate stable Router fields after --extra overrides; model constraints remain server-side."""
    obsolete = {"task_id", "n", "num_images", "reference_video", "character_image", "motion_video", "video_mode"}
    invalid = obsolete.intersection(payload)
    if invalid:
        raise IminiError("Unsupported Router fields: " + ", ".join(sorted(invalid)))
    if not isinstance(payload.get("model"), str) or not payload["model"].strip():
        raise IminiError("model is required")
    if not video:
        num = payload.get("num", 1)
        if type(num) is not int or not 1 <= num <= 4:
            raise IminiError("num must be an integer between 1 and 4")
    for key in (("reference_images", "reference_videos", "reference_audios") if video else ("images",)):
        items = payload.get(key, [])
        if items is None:
            continue
        if not isinstance(items, list) or any(not isinstance(item, dict) or
                not isinstance(item.get("url"), str) or not item["url"].strip() for item in items):
            raise IminiError(f"{key} must be an array of objects with a nonempty url")
        if key == "reference_videos":
            for item in items:
                public_url(item["url"])
    edit = video and any(v.get("reference_type") == "edit_source"
                         for v in (payload.get("reference_videos") or []))
    if not edit and (not isinstance(payload.get("prompt"), str) or not payload["prompt"].strip()):
        raise IminiError("prompt is required outside video editing")
    if len(json.dumps(payload, ensure_ascii=False).encode("utf-8")) > MAX_REQUEST_BYTES:
        raise IminiError("Request body exceeds 32 MiB; use public media URLs")


# ───────────────────────── download ─────────────────────────

def download(url: str, output_path: Path, *, logger: Logger) -> int:
    """Download `url` to `output_path`. Creates parent dirs. Returns bytes written."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    temporary = None
    try:
        size = 0
        with urllib.request.urlopen(req, timeout=120) as resp, tempfile.NamedTemporaryFile(
            dir=output_path.parent, delete=False, suffix=".part"
        ) as target:
            temporary = Path(target.name)
            while True:
                chunk = resp.read(1024 * 1024)
                if not chunk:
                    break
                target.write(chunk)
                size += len(chunk)
        temporary.replace(output_path)
        return size
    except (OSError, urllib.error.URLError, http.client.HTTPException) as e:
        raise IminiError("Download failed; resume GET polling for fresh result URLs, "
                         "do not submit a new generation task") from e
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def save_result(result: dict, task_id: str, kind: str, output: Optional[str],
                no_download: bool, *, logger: Logger) -> int:
    """Keep usable outputs on failure; stdout is paths/URLs, exit code still indicates failure."""
    failed = result.get("status") != "succeeded"
    if failed:
        err = result.get("error") or {}
        request_id = result.get("request_id") or err.get("request_id") or task_id
        logger.error(f"Task {task_id}: {err.get('code', 'UNKNOWN')} - "
                     f"{err.get('message', 'Task failed')} [request_id={request_id}]")
    items = result.get(kind) or []
    if not items:
        logger.warn(f"Task {task_id} has no {kind} outputs.")
        return 1
    paths = resolve_output_paths(Path(output).expanduser() if output else None,
                                 task_id, len(items), ".png" if kind == "images" else ".mp4")
    for item, path in zip(items, paths):
        url = item.get("url")
        if not url:
            failed = True
            logger.warn(f"Task {task_id}: output missing URL")
            continue
        if no_download:
            print(url)
            continue
        try:
            size = download(url, path, logger=logger)
            print(path.resolve())
            logger.info(f"Saved {size:,} bytes to {path}")
        except IminiError as e:
            logger.error(f"Task {task_id}: {e}")
            failed = True
    return 1 if failed else 0


# ───────────────────────── API key ─────────────────────────

def resolve_api_key(cli_value: Optional[str], *, logger: Logger) -> str:
    """Resolve the imini API key from --api-key flag, then $IMINI_API_KEY.

    Raises IminiError with a clear message if neither is set. Warns when
    --api-key is used since it may be captured by shell history.
    """
    if cli_value:
        logger.warn(
            "--api-key on the command line is captured by your shell history. "
            "Prefer `export IMINI_API_KEY=...` and unset --api-key."
        )
        return cli_value
    key = os.environ.get("IMINI_API_KEY")
    if not key:
        raise IminiError(
            "IMINI_API_KEY environment variable not set.\n"
            "  Fix: export IMINI_API_KEY='sk-...' in your shell, then rerun.\n"
            "  Do NOT paste the key into chat — it will be logged in the conversation transcript.\n"
            "  Manage keys at https://imini.ai/api-keys."
        )
    return key


# ───────────────────────── catalog (cache + live) ─────────────────────────

def _cache_dir() -> Path:
    xdg = os.environ.get("XDG_CACHE_HOME")
    base = Path(xdg) if xdg else Path.home() / ".cache"
    d = base / "imini-generate"
    d.mkdir(parents=True, exist_ok=True)
    return d


def fetch_catalog(*, refresh: bool = False, logger: Logger, ttl: int = CACHE_TTL_SECONDS) -> str:
    """Return the contents of llms.txt.

    Strategy:
    - If cache exists and is younger than `ttl` seconds (and refresh=False),
      return cached content directly. Fast and offline-friendly.
    - Otherwise try to fetch live from `LLMS_URL`. On success, update cache.
    - On live fetch failure, fall back to whatever is in cache (any age),
      warning the user. If there's no cache either, raise.
    """
    cache_file = _cache_dir() / "llms.txt"
    cache_age = float("inf")
    if cache_file.is_file():
        cache_age = time.time() - cache_file.stat().st_mtime

    if not refresh and cache_age < ttl:
        logger.debug(f"using cached catalog (age: {int(cache_age)}s)")
        return cache_file.read_text("utf-8")

    try:
        logger.debug(f"fetching live catalog from {LLMS_URL}")
        req = urllib.request.Request(LLMS_URL, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=10) as resp:
            content = resp.read().decode("utf-8")
        cache_file.write_text(content, "utf-8")
        return content
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as e:
        if cache_file.is_file():
            logger.warn(
                f"Live catalog fetch failed ({e}); using cached copy "
                f"(age: {int(cache_age / 60)}min)."
            )
            return cache_file.read_text("utf-8")
        raise IminiError(f"Could not fetch catalog and no cache available: {e}")


# Shared by the catalog CLI and both generation CLIs.
_LINE_RE = re.compile(
    r"^-\s+(?P<category>.+?)\s+"
    r"\[(?P<name>.+?)\]\((?P<doc_url>[^)]+)\):\s*"
    r"(?P<description>.*?)"
    r"(?:\s+Pricing[^:]*?:\s+(?P<pricing>.+?))?"
    r"(?:\s+Spec:\s+(?P<spec_url>\S+))?$"
)
_MODEL_ID_RE = re.compile(r"^[a-zA-Z0-9_.-]+(?:/[a-zA-Z0-9_.-]+)?$")
_TYPE_SECTIONS = {
    "Task Query": "task-query",
    "Image Models (POST /v1/images/generate)": "image",
    "Video Models (POST /v1/videos/generate)": "video",
}


def parse_catalog(content: str) -> List[Dict[str, Any]]:
    """Parse llms.txt into a list of {model_id, name, type, pricing, spec_url, …}."""
    models: List[Dict[str, Any]] = []
    section_type: Optional[str] = None
    # Join wrapped bullet descriptions before parsing Pricing / Spec fields.
    lines: List[str] = []
    for raw in content.splitlines():
        if raw.startswith((" ", "\t")) and lines and lines[-1].startswith("- "):
            lines[-1] += " " + raw.strip()
        else:
            lines.append(raw.strip())
    for raw_line in lines:
        s = raw_line.strip()
        if s.startswith("## "):
            section_type = _TYPE_SECTIONS.get(s[3:].strip())
            continue
        if not s.startswith("- ") or section_type is None:
            continue
        m = _LINE_RE.match(s)
        if not m:
            continue
        d = m.groupdict()
        candidate = (d.get("category") or "").rsplit(">", 1)[-1].strip().strip("`")
        mid = _MODEL_ID_RE.fullmatch(candidate)
        if not mid and section_type != "task-query":
            continue
        d["model_id"] = candidate if section_type != "task-query" else None
        d["type"] = section_type
        models.append(d)
    return models


def parse_models(content: str, *, type_filter: Optional[str] = None) -> List[Dict[str, Any]]:
    return [m for m in parse_catalog(content) if m["type"] in ("image", "video")
            and (type_filter is None or m["type"] == type_filter)]


def format_model_list(models: List[Dict[str, Any]]) -> str:
    """Render parsed models for --list-models output."""
    lines: List[str] = []
    for m in models:
        lines.append(f"  {m['model_id']:40}  {m['name']}")
        desc = (m.get("description") or "").strip()
        if desc:
            if len(desc) > 140:
                desc = desc[:137] + "..."
            lines.append(f"    {desc}")
        if m.get("pricing"):
            lines.append(f"    pricing: {m['pricing']}")
        if m.get("spec_url"):
            lines.append(f"    spec:    {m['spec_url']}")
        lines.append("")
    return "\n".join(lines)


# ───────────────────────── output path resolution ─────────────────────────

def resolve_output_paths(
    output: Optional[Path],
    task_id: str,
    count: int,
    default_suffix: str,
) -> List[Path]:
    """Compute output file paths given user --output and how many results came back.

    - If `output` is None → use `<cwd>/<task_id>.<suffix>` (or numbered if multiple).
    - If `output` is a directory → save into it as `<task_id>-N.<suffix>`.
    - If `output` is a file path and count == 1 → use it as-is.
    - If `output` is a file path and count > 1 → insert `-N` before the suffix.
    """
    if output is None:
        if count == 1:
            return [Path(f"{task_id}{default_suffix}")]
        return [Path(f"{task_id}-{i}{default_suffix}") for i in range(count)]

    if output.is_dir() or str(output).endswith(os.sep):
        return [output / f"{task_id}-{i}{default_suffix}" for i in range(count)]

    if count == 1:
        return [output]

    stem = output.with_suffix("").name
    suffix = output.suffix or default_suffix
    parent = output.parent
    return [parent / f"{stem}-{i}{suffix}" for i in range(count)]


# ───────────────────────── extra JSON parsing ─────────────────────────

def parse_json_arg(value: Optional[str], *, flag_name: str) -> Dict[str, Any]:
    """Parse a JSON string from a CLI flag, returning {} for None.

    Raises IminiError with a friendly message on parse failure.
    """
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as e:
        raise IminiError(f"{flag_name}: not valid JSON ({e}). Value was: {value!r}")
    if not isinstance(parsed, dict):
        raise IminiError(f"{flag_name}: expected a JSON object, got {type(parsed).__name__}")
    return parsed


# ───────────────────────── pretty payload preview ─────────────────────────

def preview_payload(payload: dict) -> str:
    """Dump payload as pretty JSON, redacting long data URIs for readability."""
    def redact(obj: Any) -> Any:
        if isinstance(obj, str) and obj.startswith("data:"):
            # Keep just the prefix so users can see something was attached.
            if len(obj) <= 64:
                return obj
            return f"{obj[:64]}...[truncated {len(obj) - 64} chars]"
        if isinstance(obj, dict):
            return {k: redact(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [redact(v) for v in obj]
        return obj

    return json.dumps(redact(payload), indent=2, ensure_ascii=False)
