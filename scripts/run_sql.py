"""Run one or more .sql files on Athena (workgroup acr) and print the results.

Usage: python scripts/run_sql.py sql/ddl/*.sql
"""

import sys
from pathlib import Path

from acr.athena import render, run_query


def main(paths: list[str]) -> None:
    for path in paths:
        result = run_query(render(Path(path).read_text(encoding="utf-8")))
        mb = result.bytes_scanned / 1024**2
        print(f"OK  {path}  ({mb:,.1f} MB scanned)")
        for row in result.rows[:25]:
            print("    " + " | ".join(row))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    main(sys.argv[1:])
