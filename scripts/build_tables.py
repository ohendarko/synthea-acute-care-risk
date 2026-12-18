"""Rebuild Athena tables from SQL files, in dependency order.

Idempotent: each table's definition is dropped and its S3 prefix cleared before its CTAS runs.
Rebuilding one table means rebuilding everything after it in the order list.
Usage:
  python scripts/build_tables.py curated            # all curated tables
  python scripts/build_tables.py derived            # cohort_candidates through model_input
  python scripts/build_tables.py derived features   # selected tables only
"""

import sys

from acr.build import LAYERS, build_layer


def main(args: list[str]) -> None:
    if not args or args[0] not in LAYERS:
        sys.exit(__doc__)
    build_layer(args[0], names=args[1:] or None)


if __name__ == "__main__":
    main(sys.argv[1:])
