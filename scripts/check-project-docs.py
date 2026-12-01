#!/usr/bin/env python3
"""Compare generated projects' README.md and AGENTS.md with the template's skeleton.

A project owns both files after the first copy (_skip_if_exists), so template
changes to them never arrive by themselves. This renders each project's own
answers and compares the parts every project shares:

- README: the badge lines, in order (a project may add more after them); the
  standard headings in order; the Versioning and Licence sections word for
  word; a "Why not an existing tool" section still holding the template's stub
  is reported, not failed.
- AGENTS: the title, the standard headings in order, and the Versioning and
  Template sections word for word.

usage: check-project-docs.py [--vcs-ref REF] [--data KEY=VALUE]... PROJECT_DIR...

REF is the template version to compare with: the latest vX.Y.Z tag of this
repository by default, HEAD for the working tree. --data overrides or adds
an answer, for a question newer than the project's answers file
(repo_public=false for a private repository). Needs uv (uvx copier).
"""

import argparse
import difflib
import pathlib
import re
import subprocess
import sys
import tempfile

TEMPLATE = pathlib.Path(__file__).resolve().parent.parent
COPIER = "copier==9.19.1"
README_ORDER = ["Development", "Why not an existing tool", "Versioning", "Licence"]
AGENTS_ORDER = ["Layout", "Conventions", "Versioning", "Template"]
README_SAME = ["Versioning", "Licence"]
AGENTS_SAME = ["Versioning", "Template"]
STUB = "Replace this paragraph: name the existing tools considered"


def latest_tag() -> str:
    out = subprocess.run(
        ["git", "-C", str(TEMPLATE), "describe", "--tags", "--abbrev=0", "--match", "v*.*.*"],
        capture_output=True, text=True, check=True,
    )
    return out.stdout.strip()


def render(project: pathlib.Path, ref: str, dest: pathlib.Path, data: list[str]) -> None:
    """Render the template with the project's answers (Copier's own keys left out)."""
    answers = [
        line for line in (project / ".copier-answers.yml").read_text().splitlines(keepends=True)
        if not line.startswith(("_", "#"))
    ]
    answers_file = dest.parent / "answers.yml"
    answers_file.write_text("".join(answers))
    subprocess.run(
        ["uvx", "--from", COPIER, "copier", "copy", "--quiet", "--defaults", "--vcs-ref", ref,
         "--data-file", str(answers_file), *[a for kv in data for a in ("-d", kv)], str(TEMPLATE), str(dest)],
        check=True, capture_output=True, text=True,
    )


def sections(text: str) -> tuple[str, list[str], dict[str, str]]:
    """The text before the first `## ` heading, the headings in order, and each section's body."""
    head, order, body, current, fenced = [], [], {}, None, False
    for line in text.splitlines():
        if line.startswith("```"):
            fenced = not fenced
        if not fenced and line.startswith("## "):
            current = line[3:].strip()
            order.append(current)
            body[current] = ""
        elif current is None:
            head.append(line)
        else:
            body[current] += line + "\n"
    return "\n".join(head), order, {k: v.strip() for k, v in body.items()}


def badges(head: str) -> list[str]:
    return [line for line in head.splitlines() if line.startswith("[![")]


def in_order(order: list[str], wanted: list[str]) -> bool:
    found = [h for h in order if h in wanted]
    return found == [h for h in wanted if h in found] and set(found) == set(wanted)


def diff(want: str, have: str, what: str) -> str:
    return "".join(difflib.unified_diff(
        (want + "\n").splitlines(keepends=True), (have + "\n").splitlines(keepends=True),
        f"template: {what}", f"project: {what}",
    ))


def check(project: pathlib.Path, ref: str, data: list[str]) -> tuple[list[str], list[str]]:
    problems, notes = [], []
    with tempfile.TemporaryDirectory() as tmp:
        dest = pathlib.Path(tmp) / "rendered"
        render(project, ref, dest, data)
        for name, order_std, same in (("README.md", README_ORDER, README_SAME), ("AGENTS.md", AGENTS_ORDER, AGENTS_SAME)):
            want_head, want_order, want = sections((dest / name).read_text())
            path = project / name
            if not path.exists():
                problems.append(f"{name}: missing")
                continue
            have_head, have_order, have = sections(path.read_text())
            std = [h for h in order_std if h in want_order]
            if not in_order(have_order, std):
                problems.append(f"{name}: headings {[h for h in have_order if h in std]}, want {std} in that order")
            for h in same:
                if h in want and have.get(h) != want[h]:
                    problems.append(f"{name}: section '{h}' differs\n" + diff(want[h], have.get(h, ""), f"{name} ## {h}"))
            if name == "README.md":
                want_badges, have_badges = badges(want_head), badges(have_head)
                if have_badges[:len(want_badges)] != want_badges:
                    problems.append("README.md: badges differ\n" + diff("\n".join(want_badges), "\n".join(have_badges), "README.md badges"))
                if STUB in have.get("Why not an existing tool", ""):
                    notes.append("README.md: 'Why not an existing tool' still holds the template's stub")
            else:
                want_title = want_head.splitlines()[0]
                have_title = have_head.splitlines()[0] if have_head else ""
                if have_title != want_title:
                    problems.append(f"AGENTS.md: title {have_title!r}, want {want_title!r}")
    return problems, notes


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--vcs-ref", help="template version to compare with (default: the latest tag)")
    parser.add_argument("--data", action="append", default=[], metavar="KEY=VALUE",
                        help="an answer to add or override, for every project given")
    parser.add_argument("projects", nargs="+", type=pathlib.Path)
    args = parser.parse_args()
    ref = args.vcs_ref or latest_tag()
    failed = 0
    for project in args.projects:
        problems, notes = check(project.resolve(), ref, args.data)
        status = "FAIL" if problems else "ok"
        print(f"{status:4} {project} (template {ref})")
        for line in problems + [f"note: {n}" for n in notes]:
            print(re.sub(r"^", "     ", line, flags=re.M))
        failed += bool(problems)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
