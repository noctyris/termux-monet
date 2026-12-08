#!/usr/bin/env python3
"""Write the GitHub release notes for a Termux:Monet version.

Commits since PREVIOUS_TAG are grouped by Conventional Commit type. The file
is written to NOTES_PATH (default: release-notes.md) and is later completed
by the workflow with the signing information.
"""

import os
import re
import subprocess

CONVENTIONAL = re.compile(
    r"^(?P<type>[A-Za-z]+)(?:\((?P<scope>[^)]*)\))?(?P<breaking>!)?:\s*(?P<description>.+)"
)
FIELD = "\x1f"
RECORD = "\x1e"
GROUPS = {
    "feat": "Features",
    "fix": "Bug fixes",
    "perf": "Performance",
    "refactor": "Refactoring",
    "revert": "Reverts",
    "docs": "Documentation",
    "build": "Build and CI",
    "ci": "Build and CI",
    "chore": "Maintenance",
    "style": "Maintenance",
    "test": "Maintenance",
}
ORDER = [
    "Features",
    "Bug fixes",
    "Performance",
    "Refactoring",
    "Reverts",
    "Documentation",
    "Build and CI",
    "Maintenance",
    "Other",
]


def git(*args):
    return subprocess.run(("git",) + args, capture_output=True, text=True, check=True).stdout


def read_commits(rev_range):
    fmt = "%H%x1f%an%x1f%s%x1f%b%x1e"
    try:
        args = ("log", rev_range, "--format=" + fmt) if rev_range else ("log", "--format=" + fmt)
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


def main():
    version = os.environ["VERSION"]
    tag = os.environ.get("TAG", "v" + version)
    previous = os.environ.get("PREVIOUS_TAG", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "noctyris/termux-monet")
    notes_path = os.environ.get("NOTES_PATH", "release-notes.md")

    commits = read_commits(previous + "..HEAD" if previous else "")
    groups = {name: [] for name in ORDER}

    for commit in commits:
        subject = commit["subject"]
        match = CONVENTIONAL.match(subject)
        if match:
            kind = match.group("type").lower()
            description = match.group("description").strip()
            prefix = (match.group("scope") or "").strip()
            if prefix:
                description = "**%s**: %s" % (prefix, description)
        else:
            kind = None
            description = subject
        if description.lower().startswith("merge "):
            continue
        if description.lower() in ("initial commit",) or description.lower().startswith("update readme"):
            # Repository housekeeping, not an app change.
            continue
        group = GROUPS.get(kind, "Other")
        line = "- %s ([%s](https://github.com/%s/commit/%s))" % (
            description,
            commit["sha"][:7],
            repo,
            commit["sha"],
        )
        groups[group].append(line)

    lines = ["## Termux:Monet " + tag, ""]
    if previous:
        lines.append(
            "Changes since [%s](https://github.com/%s/compare/%s...%s)." % (previous, repo, previous, tag)
        )
    else:
        lines.append(
            "First release of the revived fork, rebased onto current upstream Termux. "
            "Material You colors require Android 12+; the app itself runs on Android 8.0+."
        )
    lines.append("")

    for name in ORDER:
        entries = groups[name]
        if not entries:
            continue
        lines.append("### " + name)
        lines.append("")
        lines.extend(entries)
        lines.append("")

    lines.append("### Installation")
    lines.append("")
    lines.append(
        "- Download the APK matching your device ABI (`arm64-v8a` covers most phones, "
        "`universal` works everywhere)."
    )
    lines.append(
        "- The package is `com.termux`: uninstall the official Termux app before installing this fork."
    )
    lines.append("- Check the download against `sha256sums.txt`.")
    lines.append("")
    if previous:
        lines.append(
            "**Full changelog**: https://github.com/%s/compare/%s...%s" % (repo, previous, tag)
        )
        lines.append("")

    with open(notes_path, "w", encoding="utf-8") as notes:
        notes.write("\n".join(lines))

    print("Wrote %s (%d commits, %d groups)" % (notes_path, len(commits), sum(1 for g in groups.values() if g)))


if __name__ == "__main__":
    main()
