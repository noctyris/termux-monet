#!/usr/bin/env python3
"""Compute the next Termux:Monet release from the commit history.

The version follows the Conventional Commits already used in the repository:

    feat: ...          -> minor bump
    fix/perf/...: ...  -> patch bump
    <type>!: ...       -> major bump (also "BREAKING CHANGE" in the body)
    docs/ci/chore/...  -> no release on their own

Commits scoped to CI or documentation ("fix(ci): ...") never bump the
version either; only changes to the app, its libraries or the build count.

The versionCode is derived from the semantic version
(major * 100000 + minor * 1000 + patch), so 0.119.0 -> 119000 and it keeps
increasing for every patch, minor and major release.

A commit whose subject or body contains "[skip release]" suppresses the
release for that push. A workflow_dispatch can force a bump with BUMP.

Outputs are written to $GITHUB_OUTPUT: should_release, version,
version_code, tag, prerelease, previous_tag, reason.
"""

import os
import re
import subprocess

BASE_VERSION = (0, 119, 0)
CONVENTIONAL = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^)]*)\))?(?P<breaking>!)?:\s*(?P<description>.+)"
)
PATCH_TYPES = {"fix", "perf", "refactor", "revert"}
SKIP_SCOPES = {"ci", "docs", "doc", "build", "workflow", "release", "deps", "chore"}
FIELD = "\x1f"
RECORD = "\x1e"


def git(*args):
    return subprocess.run(("git",) + args, capture_output=True, text=True, check=True).stdout


def last_tag():
    try:
        return git("describe", "--tags", "--abbrev=0", "--match", "v[0-9]*").strip()
    except subprocess.CalledProcessError:
        return ""


def tag_exists(tag):
    return (
        subprocess.run(
            ("git", "rev-parse", "--verify", "--quiet", "refs/tags/" + tag),
            capture_output=True,
        ).returncode
        == 0
    )


def read_commits(rev_range):
    fmt = "%H%x1f%an%x1f%s%x1f%b%x1e"
    args = ("log", rev_range, "--format=" + fmt) if rev_range else ("log", "--format=" + fmt)
    try:
        raw = git(*args)
    except subprocess.CalledProcessError:
        return []
    commits = []
    for record in raw.split(RECORD):
        record = record.strip("\n")
        if not record:
            continue
        parts = record.split(FIELD)
        if len(parts) < 4:
            continue
        commits.append(
            {
                "sha": parts[0],
                "author": parts[1],
                "subject": parts[2].strip(),
                "body": FIELD.join(parts[3:]).strip(),
            }
        )
    return commits


def classify(commit):
    match = CONVENTIONAL.match(commit["subject"])
    breaking = (
        bool(match and match.group("breaking"))
        or "BREAKING CHANGE" in commit["body"]
        or "BREAKING-CHANGE" in commit["body"]
    )
    kind = match.group("type").lower() if match else None
    scope = (match.group("scope") or "").strip().lower() if match else ""
    return kind, scope, breaking


def parse_version(tag):
    match = re.match(r"^v(\d+)\.(\d+)\.(\d+)$", tag)
    if not match:
        raise SystemExit("Unsupported tag format: " + tag)
    return tuple(int(part) for part in match.groups())


def main():
    forced = (os.environ.get("BUMP") or "auto").strip().lower()
    previous = last_tag()
    commits = read_commits(previous + "..HEAD" if previous else "")

    head_text = ""
    if commits:
        head_text = (commits[0]["subject"] + "\n" + commits[0]["body"]).lower()

    bump = "none"
    should_release = True
    reason = ""

    if "[skip release]" in head_text:
        should_release = False
        reason = "HEAD requests [skip release]"
    elif not commits:
        if forced in ("major", "minor", "patch"):
            # A manual dispatch can rebuild and publish a release even when no
            # commit landed since the last tag.
            should_release = True
            bump = forced
            reason = "manual %s release without new commits" % forced
        else:
            should_release = False
            reason = "no commits since " + (previous or "the beginning of the history")
    else:
        for commit in commits:
            kind, scope, breaking = classify(commit)
            if scope in SKIP_SCOPES:
                # A CI or documentation fix is not an app change.
                continue
            if breaking:
                bump = "major"
            elif kind == "feat" and bump != "major":
                bump = "minor"
            elif kind in PATCH_TYPES and bump == "none":
                bump = "patch"
            elif kind is None and not commit["subject"].startswith("Merge ") and bump == "none":
                # A non-conventional commit is still a change worth releasing.
                bump = "patch"
        if forced in ("major", "minor", "patch"):
            bump = forced
        if bump == "none":
            should_release = False
            reason = "only documentation, CI or maintenance commits"

    if previous:
        base = parse_version(previous)
    else:
        base = BASE_VERSION

    if not previous:
        bump = "initial"
        version = BASE_VERSION
    else:
        major, minor, patch = base
        if bump == "major":
            version = (major + 1, 0, 0)
        elif bump == "minor":
            version = (major, minor + 1, 0)
        elif bump == "patch":
            version = (major, minor, patch + 1)
        else:
            version = base

    version_string = ".".join(str(part) for part in version)
    tag = "v" + version_string
    version_code = version[0] * 100000 + version[1] * 1000 + version[2]

    if should_release and tag_exists(tag):
        should_release = False
        reason = "release " + tag + " already exists"

    if should_release and not reason:
        reason = "%s bump from %d commit(s) since %s" % (
            bump,
            len(commits),
            previous or "the initial import",
        )

    outputs = {
        "should_release": "true" if should_release else "false",
        "version": version_string,
        "version_code": str(version_code),
        "tag": tag,
        "prerelease": "true" if "-" in version_string else "false",
        "previous_tag": previous,
        "reason": reason,
    }

    output_path = os.environ.get("GITHUB_OUTPUT")
    if output_path:
        with open(output_path, "a", encoding="utf-8") as output:
            for key, value in outputs.items():
                output.write("%s=%s\n" % (key, value))
    for key, value in outputs.items():
        print("%s=%s" % (key, value))


if __name__ == "__main__":
    main()
