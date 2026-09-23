#!/usr/bin/env python3
"""Resume a image task without creating a new paid generation."""
import argparse
import sys

import _imini_common as imini


def parse_args(argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--task-id", required=True)
    p.add_argument("--output", "-o")
    p.add_argument("--timeout", type=imini.positive_seconds, default=imini.IMAGE_TIMEOUT_DEFAULT,
                   help="Polling budget in seconds; downloads have separate timeouts.")
    p.add_argument("--no-download", action="store_true", help="Print result URLs instead of saving files.")
    p.add_argument("--api-key", help="Prefer the IMINI_API_KEY environment variable.")
    p.add_argument("--quiet", "-q", action="store_true")
    p.add_argument("--verbose", "-v", action="store_true")
    return p.parse_args(argv)


def main(argv):
    args = parse_args(argv)
    logger = imini.Logger(quiet=args.quiet, verbose=args.verbose)
    try:
        key = imini.resolve_api_key(args.api_key, logger=logger)
        result = imini.poll(imini.IMAGE_QUERY, args.task_id, key,
                            timeout=args.timeout, start_interval=2, logger=logger)
        return imini.save_result(result, args.task_id, "images", args.output,
                                 args.no_download, logger=logger)
    except imini.IminiError as e:
        logger.error(f"Task {args.task_id}: {e}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
