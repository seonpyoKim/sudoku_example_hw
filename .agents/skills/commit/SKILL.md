---
name: commit
description: >-
  Creates verified, atomic Conventional Commits in Git for the sudoku_example_hw project.
  Use this skill whenever a logical unit of work is completed or when the user asks to save/commit changes to Git.
---

# Project Commit Skill (`sudoku_example_hw`)

Follow these steps in order whenever committing a completed unit of work:

## 1. Inspect Working Tree & Diff
1. Run `git status` and `git diff` to review all modified and untracked files.
2. Confirm no temporary artifacts (`__pycache__/`, `.pytest_cache/`, `*.pyc`, scratch files) or unrelated edits are included.

## 2. Run Pre-Commit Verification
1. If `tests/` contains test files, run the automated test suite in the `sudoku` Conda environment:
   `$env:QT_QPA_PLATFORM="offscreen"; conda run -n sudoku pytest -q`
2. Do **not** create a commit if any test fails; fix the failure first.

## 3. Stage Atomic Changes Explicitly
1. Stage only the specific files belonging to the current work unit:
   `git add <file1> <file2> ...`
2. Verify staged contents with `git diff --cached --stat`.

## 4. Commit with Conventional Commit Format
1. Create the commit using Conventional Commits format:
   `<type>(<scope>): <imperative summary>`
   - Allowed `<type>`: `feat`, `fix`, `refactor`, `test`, `docs`, `chore`
   - Allowed `<scope>`: `init`, `board`, `solver`, `generator`, `ui`, `tests`, `workflow`, `build`
2. Include a concise body summarizing key components added or changed when helpful.

## 5. Post-Commit Check
1. Run `git log -n 1 --stat` and `git status -sb` to confirm the commit was recorded cleanly.
2. Do **not** run `git push` unless the user explicitly asks to push to the remote repository.
