"""Rebuild the curated Parquet tables from the raw tables.

Idempotent: for each table it drops the old definition, clears its S3 prefix,
then runs the CTAS in sql/curated/<table>.sql.
Usage: python scripts/build_curated.py [table ...]
"""

import sys
from pathlib import Path

import boto3

from acr.athena import render, run_query, stack_output

TABLES = ["patients", "encounters", "conditions", "medications", "observations"]


def clear_prefix(bucket: str, prefix: str) -> None:
    boto3.resource("s3").Bucket(bucket).objects.filter(Prefix=prefix).delete()


def build(table: str) -> None:
    run_query(f"DROP TABLE IF EXISTS curated_{table}")
    clear_prefix(stack_output("DataBucketName"), f"curated/{table}/")
    sql = render(Path(f"sql/curated/{table}.sql").read_text(encoding="utf-8"))
    result = run_query(sql)
    print(f"OK  curated_{table}  ({result.bytes_scanned / 1024**2:,.1f} MB scanned)")


if __name__ == "__main__":
    for t in sys.argv[1:] or TABLES:
        build(t)
