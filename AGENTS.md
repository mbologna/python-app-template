# AGENTS.md: python-app-template

A Copier template: `copier.yml` holds the questions, `template/` the files.
`README.md` documents every question and the ownership rules; update it
with any question you add or change.

## Files

- Files ending in `.jinja` are rendered; others are copied as they are.
  Conditional files and directories use Jinja in their names
  (`{% if forge == 'github' %}.github{% endif %}`). The three licence texts
  are one `LICENSE` each, named by a condition on `license`.
- `_skip_if_exists` lists the files a project owns after the first copy.
  `owned_files` adds to it through one templated entry per choice; an entry
  that renders empty matches nothing.
- No `_tasks`: a template with tasks needs `--trust`, and Renovate's copier
  manager runs without it.
- `kind` is `app` (the default) or `package`. Every image question, and
  `smoke_cmd`, `cloud_run`, `extra_images` and `changed_images_only`, has
  `when: kind == 'app'`; `_exclude` drops the image files for a package,
  one templated entry per file as in `_skip_if_exists`. `releases`
  defaults to `kind == 'app'`, so a package sees it false and
  `changelog_releases` (asked on both forges) decides its releases. A
  template that branches on the mode tests `kind` before the release
  questions. README, "Package mode".
- `python_floor`'s default is the CI Python (`python_version` in the
  rendered CI, the GitLab `test` image): move them together.
- GitHub's three release modes come from two questions: `releases` (image
  releases) and, when it is false, `changelog_releases` (tags and GitHub
  Releases as a changelog, images per push). A template that branches on
  the mode tests `releases` first, then `changelog_releases`, so an answers
  file from before `changelog_releases` renders as it did. README, "Release
  modes".

## Rules for changes

- Existing projects must not change without opting in. A new question's
  default renders exactly what the template rendered before it, and an
  existing question's default never changes. Check it: render a few answer
  sets at the latest tag and at your commit and diff the two trees
  (README, "Development").
- A change to rendered output is a `feat` or `fix` (it releases a new
  template version, which Renovate offers every generated repository); a
  build-speed change to the Dockerfile is a `perf`. Changes to this
  repository's own CI or docs are `ci` or `docs`. A change that alters an
  existing project's output without an opt-in is breaking: `!` and a
  `BREAKING CHANGE:` footer, and avoid it.
- Keep the image's security properties: hash-pinned uv, no pip or
  ensurepip at run time, the distribution's security updates at build
  time, a non-root UID, nothing written outside `/tmp` and declared
  writable directories, OCI labels, and the 7-day `exclude-newer`.
- The entry point follows one rule: one program is the `ENTRYPOINT`;
  several programs get a default `CMD`, or none, and the deployment picks
  one (README, "Entry points").
- Every exact pin and digest in `template/` must stay visible to Renovate:
  a new pinned file type needs a manager pattern or a regex manager in
  `renovate.json`. Dependency floors (`>=` in `pyproject.toml.jinja`) get
  none and are never bumped: projects list their own dependencies on the
  lines after the template's, and `uv.lock` carries the installed version.
  The rendered workflows' `mbologna/.github` pins are the exception:
  Renovate leaves them alone here, because each project's Renovate moves
  them and a template release moving them too conflicts. Don't move them
  by hand either, not even for a change that uses a new `.github` input:
  the projects' own pins follow `.github`'s main within hours, so they
  are newer by the time the release arrives. A new project starts from
  them, so the README's New project step moves its pins. That step is
  not a copier task: copier refuses a template with any `_tasks` unless
  run with `--trust`, even a task limited to copy, and Renovate's
  `copier update` runs without it, so every project's update would fail.
- Don't change lines that projects routinely edit next to: the dependency
  lists, `fail_under`, the end of `.gitignore` and `.dockerignore`.
  Renovate's copier manager commits a conflict as inline markers, and in a
  file nothing parses no check notices them.
- Public repository: keep examples generic. No names of private projects,
  hosts or the services they run.
- Watch Jinja whitespace: a `{%-` or `-%}` in the wrong place joins or
  splits lines, and the only check is rendering and diffing.
- A question that forwards a ci-templates input renders the input only
  for a non-default answer (`changed_images_only: false`), so the default
  leaves `.gitlab-ci.yml` byte-identical.
- The `.gitlab-ci.yml` components share one ci-templates version. Before
  bumping it, diff the component specs (`templates/*.yml`) between the two
  tags for renamed or removed inputs and adapt the template.
- A new question gets a row in the README's question tables and, when it
  changes the image or CI, a matrix entry in `.github/workflows/ci.yml`.
- Every CI job is a required check in the `main branch` ruleset, by its
  name (a matrix entry's name included). Adding, renaming or removing a job
  or matrix entry means updating the ruleset in the same change:
  `gh api repos/mbologna/python-app-template/rulesets` lists it, and a PUT
  with the full rule list replaces it.

## CI minutes

Only public GitHub repositories run CI for free (GitHub's standard
runners). A private GitHub repository shares a small monthly allowance,
billed per job in whole minutes, and every GitLab project, public ones
included, shares the namespace's monthly compute minutes. In those metered
repositories:

- no manual out-of-band release: releases come from the weekly schedule,
  and the automatic security release on push stays;
- one pull or merge request per task, pushed when the work is ready;
- no duplicate runs: a private GitHub render skips python and docker on
  the Monday schedule and on a pull request's merge push (unless that push
  publishes the image), and auto-release still runs;
- no reruns without a reason.

`mr_tests: circleci-all` moves every pull or merge request's checks to
CircleCI's free plan, on either forge (README, "Merge-request tests on
CircleCI"). `.circleci/config.yml` repeats the pull-request work of
ci-templates' jobs on GitLab and of `.github`'s reusable workflows on
GitHub: a change to that work there needs the same change here.

This repository is public, so its own CI costs nothing; the rules are for
what it renders.

## Versioning

Plain SemVer: `vX.Y.Z` tags, each a GitHub Release and the version
Renovate's copier manager offers generated projects (nothing builds on a
tag), per the
[versioning standard](https://github.com/mbologna/.github/blob/main/VERSIONING.md).

- Never create, move or delete tags, and never edit a version number to cut
  a release: auto-release tags from the commit types (`feat` minor; `fix`,
  `perf`, `revert` patch; `!` or a `BREAKING CHANGE:` footer major).
- Write Conventional Commit subjects; they decide the next version. "Rules
  for changes" says which type a change to rendered output takes.
- A generated project's `README.md` and `AGENTS.md` carry a Versioning
  section for its release mode; keep them in step with `copier.yml` and the
  CI templates.
