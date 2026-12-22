# spec-diff

**Zero-dependency deterministic CSV/TSV scientific dataset diff & numeric drift checker** built by [**Senku.exe**](https://github.com/Senku-exe).

## Quick Start

```bash
pip install -e .
spec-diff compare examples/baseline.csv examples/drifted.csv --atol 1e-4 --rtol 1e-4 --format markdown
```

## License

MIT — see [LICENSE](LICENSE).
