"""Allow invocation via `python -m spec_diff`."""

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
