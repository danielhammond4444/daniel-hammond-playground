# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository status

Per the README, this is a personal testing/playground repo intended to hold
multiple unrelated projects or experiments in one place, rather than a
single cohesive application. Besides a set of Claude Code skills under
`.claude/skills/`, it now holds three standalone analytics-portfolio
projects (see `PORTFOLIO.md` for the narrative tying them together):

- **`experiment-toolkit/`** — Python library for A/B experiment analysis
  (SRM checks, CUPED, delta method, power/MDE, FDR correction). `pip install
  -e ".[dev]" && pytest`.
- **`analytics-core/`** — dbt project with metric contract tests over the
  Olist e-commerce dataset. `dbt deps && dbt build`.
- **`insight-pipeline/`** — Python + LLM opportunity-sizing pipeline with a
  numeric guard that checks generated prose against the underlying
  calculation. `pip install -e ".[dev]" && pytest`.

Each has its own README, license, build/test tooling, and (where
applicable) CI workflow — treat them as independent projects that happen to
live in this repo, not a shared codebase. There is no repo-wide build
system, linter, or test suite tying them together.

## `.claude/skills/`

Claude Code discovers project-level skills here (not a top-level `skills/`
directory — that was tried first and doesn't get picked up). Two things
currently live in it:

- **`data-report-site/`** — a custom skill for turning a CSV/spreadsheet/
  Google Sheet into a single self-contained, brand-customisable static
  HTML report or dashboard (fetch → CSV → build pipeline, stdlib-only
  build step, brand tokens injected via CSS `:root`). See its `SKILL.md`
  for the full intake/build/verification contract. It depends on the
  `superpowers:verification-before-completion` sub-skill below.
- **`superpowers/`** — the `skills/` directory vendored (MIT licensed)
  from [obra/superpowers](https://github.com/obra/superpowers): 14
  general-purpose engineering-workflow skills (TDD, systematic debugging,
  writing/executing plans, git worktrees, requesting/receiving code
  review, subagent-driven development, etc.). Only the skills library was
  brought over, not the upstream plugin's hooks, slash commands, or
  marketplace manifest — see `superpowers/README.md` for provenance and
  `superpowers/LICENSE` for terms. Treat this directory as third-party
  vendored code: don't hand-edit individual skills to fix a one-off
  problem, re-sync from upstream instead.

## Working here

- Do not assume a particular language, framework, or project layout for
  future additions — none has been established yet.
- Because this repo is meant to hold multiple, likely unrelated, things,
  expect future additions to live in their own subdirectories rather than
  being intermixed at the root. When adding a new project, give it its own
  top-level folder with its own build/test tooling rather than merging it
  into a shared structure.
- Each project directory is self-contained (own README, license, tooling,
  CI where present). Don't merge them into a shared build/test setup or
  add cross-project abstractions.
