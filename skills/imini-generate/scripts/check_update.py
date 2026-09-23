#!/usr/bin/env python3
"""Explicit, read-only release check. Never imported by generation scripts."""
import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from _version import VERSION

REPOSITORY_URL = "https://github.com/imini-ai/imini-api-integration-skill"
RELEASE_API = "https://api.github.com/repos/imini-ai/imini-api-integration-skill/releases/latest"
MAX_RESPONSE_BYTES = 64 * 1024
TIMEOUT_SECONDS = 3
SEMVER = re.compile(
    r"v?(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)"
    r"(?:-([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
    r"(?:\+([0-9A-Za-z-]+(?:\.[0-9A-Za-z-]+)*))?"
)


def version_key(value):
    """SemVer precedence; build metadata does not affect ordering."""
    match = SEMVER.fullmatch(value) if isinstance(value, str) else None
    if not match:
        raise ValueError("Release version is not valid SemVer.")
    prerelease = match[4]
    identifiers = []
    for part in prerelease.split(".") if prerelease else []:
        if part.isdigit():
            if len(part) > 1 and part.startswith("0"):
                raise ValueError("Invalid numeric prerelease identifier.")
            identifiers.append((0, int(part)))
        else:
            identifiers.append((1, part))
    return (int(match[1]), int(match[2]), int(match[3]),
            prerelease is None, tuple(identifiers))


def latest_release():
    request = urllib.request.Request(RELEASE_API, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": f"imini-skill-update-check/{VERSION}",
    })
    with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = response.read(MAX_RESPONSE_BYTES + 1)
    if len(body) > MAX_RESPONSE_BYTES:
        raise ValueError("Release response is too large.")
    release = json.loads(body)
    if not isinstance(release, dict):
        raise ValueError("Invalid release response.")
    if release.get("draft") is not False or release.get("prerelease") is not False:
        raise ValueError("Response is not a published stable release.")
    tag = release.get("tag_name")
    key = version_key(tag)
    if not key[3]:
        raise ValueError("Latest release tag is a prerelease.")
    # Construct a trusted link; never display instructions or URLs from the body.
    link = f"{REPOSITORY_URL}/releases/tag/{urllib.parse.quote(tag, safe='')}"
    return tag, key, link


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--version", action="store_true", help="Show installed version offline.")
    action.add_argument("--check-update", action="store_true", help="Check the latest stable GitHub Release.")
    args = parser.parse_args(argv)
    if args.version:
        print(VERSION)
        return 0
    try:
        installed = version_key(VERSION)
        tag, latest, link = latest_release()
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            reason = "No published release found, or the repository is unavailable."
        elif exc.code in (403, 429):
            reason = "GitHub denied or rate-limited the request; try again later."
        else:
            reason = f"GitHub returned HTTP {exc.code}."
        print(f"Update check unavailable: {reason} Installed: {VERSION}. No files changed.", file=sys.stderr)
        return 1
    except (OSError, ValueError, urllib.error.URLError):
        print(f"Update check unavailable: network or invalid release response. Installed: {VERSION}. No files changed.", file=sys.stderr)
        return 1
    print(f"Installed: {VERSION}; latest stable release: {tag}.", file=sys.stderr)
    if latest > installed:
        print(f"Update available. Release notes: {link}", file=sys.stderr)
        print("Use your original installer/plugin manager to update, or follow references/updates.md. No files changed.", file=sys.stderr)
    elif latest == installed:
        print("Already on the latest stable version.", file=sys.stderr)
    else:
        print("Installed version is ahead of the latest stable release; no downgrade suggested.", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
