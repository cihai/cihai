<!--
Open an issue before sending behavioral or API pull requests. Read the
repository's REVIEW.md plus:
- https://github.com/cihai/.github/blob/HEAD/AI_POLICY.md
- https://github.com/cihai/.github/blob/HEAD/WRITING.md
Use N/A where a prompt does not apply (docs-only, lockfile bump, pure refactor).
-->

Closes # <!-- or N/A for docs, lockfile bump, or typo -->

### 1. Owner and boundary

- Rule changed and module/package that owns it:
- Sibling entry points checked (`sync`/`async`, CLI/API, single/batch, or `N/A`):
- Why this belongs here (owner fix, boundary adapter, or single-PR ownership transfer):

### 2. Failure before the fix (`N/A` for docs, lockfile bumps, or pure refactors)

- Baseline (`<base>` commit, or `<pre_fix_head>` SHA if fixing a defect introduced in this PR):
- Failing input / command and observed failure before the fix:

### 3. Verification and tool disclosure

- Repository gates run (plus production-only revert check for behavioral fixes, or `N/A`):
- `.github/workarounds.toml` updates (`None` if none):
- Tool use: <!-- which tool, what it did, and what you verified yourself; None is an answer -->
