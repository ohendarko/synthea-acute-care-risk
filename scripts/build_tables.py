"""Rebuild Athena tables from SQL files, in dependency order.

Idempotent: each table's definition is dropped and its S3 prefix cleared before its CTAS runs.
Rebuilding one table means rebuilding everything after it in the order list.
Usage:
  python scripts/build_tables.py curated            # all curated tables
  python scripts/build_tables.py derived            # cohort_candidates through model_input
  python scripts/build_tables.py derived features   # selected tables only
"""

import sys
from pathlib import Path

import boto3

from acr.athena import render, run_query, stack_output

LAYERS = {
    "curated": {
        "sql_dir": "sql/curated",
        "prefix": "curated",
        "table": "curated_{name}",
        "order": ["patients", "encounters", "conditions", "medications", "observations"],
    },
    "derived": {
        "sql_dir": "sql/cohort",
        "prefix": "derived",
        "table": "{name}",
        "order": ["cohort_candidates", "cohort", "outcome", "features", "model_input"],
    },
}


def build(layer: str, name: str) -> None:
    cfg = LAYERS[layer]
    table = cfg["table"].format(name=name)
    run_query(f"DROP TABLE IF EXISTS {table}")
    bucket = boto3.resource("s3").Bucket(stack_output("DataBucketName"))
    bucket.objects.filter(Prefix=f"{cfg['prefix']}/{name}/").delete()
    sql = render(Path(cfg["sql_dir"], f"{name}.sql").read_text(encoding="utf-8"))
    result = run_query(sql)
    print(f"OK  {table}  ({result.bytes_scanned / 1024**2:,.1f} MB scanned)")


def main(args: list[str]) -> None:
    if not args or args[0] not in LAYERS:
        sys.exit(__doc__)
    layer, names = args[0], args[1:] or LAYERS[args[0]]["order"]
    for name in names:
        build(layer, name)


if __name__ == "__main__":
    main(sys.argv[1:])
