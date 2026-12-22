# Changelog

All notable changes to **spec-diff** are documented in this file.

## [0.5.0] - 2026-12-23

### Added
- `columns`, `head`, `tail`, `count-unique`, `has-column`, `col-count`, and `sample` subcommands.
- `--format json` on `columns`, plus `--version` flag.

## [0.4.0] - 2026-12-22

### Added
- `--format json` output on `stats` and `schema`.
- `spec-diff row-count <dataset>` command.

## [0.3.0] - 2026-12-22

### Added
- `spec-diff stats <dataset>` for per-column numeric summary stats.
- Repeatable `--ignore-column` filter on `compare`.
- `--key <col>` row alignment before comparing out-of-order CSV/TSV files.
- `CONTRIBUTING.md`, `SECURITY.md`, and SPDX `pyproject.toml` metadata.

## [0.2.0] - 2026-12-22

### Added
- `spec-diff schema <baseline> <candidate>` command for header-only drift checks.
- Composite GitHub Action (`action.yml`).

## [0.1.0] - 2026-12-22

### Added
- Initial zero-dependency CSV/TSV diff and numeric drift checker (`compare`, tolerances `--atol`/`--rtol`, `table`/`markdown`/`json` formats, CI, and tests).
