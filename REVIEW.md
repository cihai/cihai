# Code and architecture review (`cihai/cihai`)

Posture: `experimental` (pre-1.0 CJK character lookup library and dataset/plugin
application container).

[Posture](https://github.com/cihai/.github/blob/HEAD/CONTRIBUTING.md#posture)
defines `experimental`, `stable` and `private`.

Review the complete change against `<base>`, including untracked files. Report
all findings in one pass without editing files. Follow
[.github/WRITING.md](.github/WRITING.md) and
[cihai/.github/WRITING.md](https://github.com/cihai/.github/blob/HEAD/WRITING.md).

## Module and ecosystem ownership

| Module / package | Owns | Must not own |
| --- | --- | --- |
| `src/cihai/core.py` | `Cihai` application initialization, safe default-config copying, dataset and plugin registration | Unconditional `TypeGuard` narrowings returning `True` without runtime checks, or mutating `DEFAULT_CONFIG` and caller dicts in place |
| `src/cihai/config.py`, `src/cihai/_internal/config_reader.py`, `src/cihai/constants.py` | JSON/YAML config loading, XDG/tilde/env template expansion, default path constants | Import-time filesystem writes or mutating caller mappings |
| `src/cihai/db.py`, `src/cihai/extend.py` | SQLAlchemy `Database` engine/session reflection (`AutomapBase`), `Dataset` and `DatasetPlugin` contracts | Plugin table collisions clobbering core `Unihan` tables, or silent exception swallowing (`except Exception: pass`) |
| `src/cihai/data/unihan/` (`bootstrap.py`, `dataset.py`, `constants.py`), `src/cihai/conversion.py` | Loading `unihan_etl` output into `cihai`'s `Unihan` SQL table, `lookup_char` / `reverse_char` / `with_fields` queries, variant tag parsing (`UnihanVariants`) | Re-implementing raw Unihan archive downloading or field normalization owned by `cihai/unihan-etl`, or CLI presentation |
| Upstream `cihai/unihan-etl` / downstream `cihai/cihai-cli` | Raw Unicode Unihan extraction (`unihan-etl`) and terminal CLI argument/output formatting (`cihai-cli`) | Cross-layer duplication of `cihai` session lifecycle or unverified `unihan-db` dependency claims in `cihai` docs |

### Adapter versus duplicated rule

`cihai.data.unihan` adapts `unihan_etl.core.Packager` exports into `cihai`'s
reflected SQLAlchemy `Unihan` table and variant iterators, while `cihai-cli`
adapts `Cihai` queries to terminal output. Block when `cihai` re-parses raw
Unihan text archives owned by `unihan_etl` or imports another package's
`_internal` modules.

### Changing the map

Do not `BLOCK` against `<base>:REVIEW.md`'s prior owner row when a pull request
migrates an invariant cleanly to a single owner, updates callers, tests, and
`REVIEW.md` in the same diff, and states the old and new owner in the pull
request description. Before blocking on placement, state the strongest case
that the change is a valid boundary adapter or ownership transfer and explain
why that case fails.

### Rejected here

- **Unconditional `TypeGuard` or `TypeIs` narrowings**
  ([`4908657`](https://github.com/cihai/cihai/commit/4908657)):
  `is_valid_config` in `src/cihai/core.py` carries `TypeGuard[ConfigDict]`
  while returning `True` unconditionally on trunk as migration debt. Do not add
  `TypeGuard`, `TypeIs`, or `typing.cast` narrowings unless every narrowed key
  and value type is checked at runtime (see `is_unihan_row` in
  `src/cihai/data/unihan/dataset.py` for runtime-checked narrowing), and never
  silence `ty` or `ruff` with bare `# type: ignore` or `# noqa`.
- **Mutating `DEFAULT_CONFIG`, `UNIHAN_CONFIG`, or caller dictionaries in
  place** (`src/cihai/core.py`, `src/cihai/config.py`): Copy nested defaults
  (`copy.deepcopy`) before merging user overrides or expanding XDG path
  templates so separate `Cihai()` instances and caller-supplied dicts remain
  isolated.
- **Import-time side effects or unisolated user directories**
  (`src/cihai/log.py`, `src/cihai/constants.py`, `tests/`): Keep module imports
  free of filesystem creation, database connections, network access, and global
  logging reconfiguration; redirect `HOME` and XDG paths through `set_home` and
  `tmp_path` fixtures in tests and doctests.
- **Unverified cross-package dependency claims or plugin table clobbering**
  (`src/cihai/extend.py`, `AGENTS.md`): Do not claim `cihai` depends on
  `unihan-db` unless `pyproject.toml` declares it, and ensure `DatasetPlugin`
  additions namespace their tables rather than overwriting `cihai`'s `Unihan`
  table.

## Regression baseline and decision

1. For bug fixes and behavioral changes, prove the regression test fails on
   `<base>` (or on `<pre_fix_head>` when fixing a defect introduced earlier in
   the same open pull request) through public `Cihai` or `Unihan` entry points
   without mocking the owning module under test.
2. Run the production-only revert check (for behavioral changes),
   `uv run ruff check .`, `uv run ruff format . --check`,
   `uv run ty check --error-on-warning`, `uv run pytest`, and the shared
   `check-workarounds` action in CI.
3. Require temporary upstream workarounds to be declared in
   `.github/workarounds.toml` with a pinned issue URL, a
   `pypi:<pkg>>=<version>` removal predicate (or `issue_only = true` with
   `reason_no_lock`), and the workaround `id` cited in source, verified by the
   shared `check-workarounds` action in CI.
4. Emit `BLOCK` or `NO FINDINGS` (plus optional non-blocking `NOTE` items).
   Every `BLOCK` must cite the file and rule or failing input and state a
   concrete test, command, or code observation that would prove the finding
   wrong.

## Verdict

These rules decide which findings block.

- **Base run**: A finding that code misbehaves shows its check run on `<base>`
  and on the change, with one line of output from each.
- **Existing and separate**: Behavior `<base>` already has does not block.
  Report it as a `NOTE`, unless the change adds a promise the behavior breaks;
  then the broken promise is the finding.
- **Unverified**: A gate nobody ran is unverified. Name the command that would
  run it. It holds the merge until someone runs it, and it does not make the
  verdict `BLOCK`.
- **Behavior defects**: A behavior defect blocks when a caller can reach it in
  a supported environment, or when it breaks a promise in the pull request
  description, a docstring, help text or the changelog. Otherwise it is a
  `NOTE`.
- **Checks and claims**: A weakened check, a rule written in a second place and
  a behavior claimed as tested with no test that bites block whether or not a
  caller reaches them.
