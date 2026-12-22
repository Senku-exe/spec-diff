# spec-diff

**Zero-dependency deterministic CSV/TSV scientific dataset diff & numeric drift checker** built by [**Senku.exe**](https://github.com/Senku-exe).

## Features

- **Zero runtime dependencies** — pure Python `>=3.10` standard library.
- **Numeric drift tolerances** — row-by-row comparisons with `--atol`/`--rtol`, `max_abs_diff`, `rmse`, and mean tracking.
- **Schema checks** — fast `schema` subcommand for added/removed columns.
- **CI-native output** — `table`, `markdown`, and `json` outputs plus composite GitHub Action (`action.yml`).

## Quick Start

```bash
pip install -e .

spec-diff compare examples/baseline.csv examples/drifted.csv --atol 1e-4 --rtol 1e-4 --format markdown
spec-diff schema examples/baseline.csv examples/drifted.csv
```

## GitHub Action Usage

```yaml
- uses: Senku-exe/spec-diff@main
  with:
    baseline: examples/baseline.csv
    candidate: examples/drifted.csv
    atol: "1e-4"
    rtol: "1e-4"
```

## License

MIT — see [LICENSE](LICENSE).
