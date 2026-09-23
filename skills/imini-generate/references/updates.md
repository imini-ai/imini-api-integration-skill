# Versions and updates

Run these commands only when the user asks to inspect the installed version or
check for updates. `${SKILL_DIR}` means the installed `imini-generate` folder.

```bash
python3 "${SKILL_DIR}/scripts/check_update.py" --version
python3 "${SKILL_DIR}/scripts/check_update.py" --check-update
```

- `--version` is offline and prints the bundled version to stdout.
- `--check-update` makes one unauthenticated GET to this repository's GitHub
  latest-release API. It sends the skill version in the User-Agent, but no API
  key, prompts, or user/account identifiers. GitHub can see normal connection
  metadata, including the requester's public IP.
- Only published stable SemVer releases are compared, numerically. Branch
  pushes and prereleases are not upgrade notifications. An installed development
  version ahead of the release is not a reason to downgrade.
- Checking uses a 3-second network timeout and no retries. Exit code 0 means the
  comparison completed (whether or not an update exists); 1 means unavailable;
  2 means invalid CLI arguments. A missing Release, timeout, or rate limit means
  "not checked", not "up to date". Check messages go to stderr.
- There are no background checks, cache writes, automatic upgrades, or hooks in
  generation/polling. A failed check does not change normal generation behavior.
- This is a skill release version, not an API version or an API compatibility
  guarantee. Continue to consult the model's current public Spec.

## Apply an update

Read the linked release notes first. Ask the user before updating installed
files; version-check permission is not upgrade permission. Use the original
installer or plugin manager and respect pinned versions. For a manual copy,
replace the complete skill folder from the chosen official release after backing
up local edits; do not replace just the VERSION file. For a clone/symlink install,
review local changes before updating the checkout to the chosen release.

Do not rewrite a plugin manager's cache or update files while generation scripts
are running. Reload the skill/session as required by the host after installation.
Users of older versions without this command must upgrade through their original
installation method once; they cannot receive this feature from a branch push.

## Release maintenance

Keep `skills/imini-generate/VERSION`, root `VERSION`, SKILL metadata, and all
plugin manifest versions aligned. Runtime scripts read the installed VERSION
file; copying only the skill folder must still work. Run the offline version
tests before publishing a GitHub Release with a stable tag such as `v0.6.0`.
Do not publish a development branch as a stable release merely to trigger checks.
