"""Build Athena tables from the SQL files: raw DDL, curated CTAS and derived CTAS.

database and prefix let the same SQL build an isolated copy (used by integration tests).
"""

from pathlib import Path

import boto3

from acr.athena import DATABASE, render, run_query, stack_output

SQL_ROOT = Path(__file__).resolve().parents[2] / "sql"

LAYERS = {
    "curated": {
        "dir": "curated",
        "s3": "curated",
        "table": "curated_{name}",
        "order": ["patients", "encounters", "conditions", "medications", "observations"],
    },
    "derived": {
        "dir": "cohort",
        "s3": "derived",
        "table": "{name}",
        "order": ["cohort_candidates", "cohort", "outcome", "features", "model_input"],
    },
}


def clear_prefix(prefix: str) -> None:
    bucket = boto3.resource("s3").Bucket(stack_output("DataBucketName"))
    bucket.objects.filter(Prefix=prefix).delete()


def create_raw_tables(database: str = DATABASE, prefix: str = "") -> None:
    for path in sorted((SQL_ROOT / "ddl").glob("raw_*.sql")):
        run_query(render(path.read_text(encoding="utf-8"), prefix=prefix), database=database)


def build_table(layer: str, name: str, database: str = DATABASE, prefix: str = "") -> int:
    """Drop, clear and rebuild one table. Returns bytes scanned."""
    cfg = LAYERS[layer]
    table = cfg["table"].format(name=name)
    run_query(f"DROP TABLE IF EXISTS {table}", database=database)
    clear_prefix(f"{prefix}{cfg['s3']}/{name}/")
    sql = (SQL_ROOT / cfg["dir"] / f"{name}.sql").read_text(encoding="utf-8")
    return run_query(render(sql, prefix=prefix), database=database).bytes_scanned


def build_layer(
    layer: str, database: str = DATABASE, prefix: str = "", names: list[str] | None = None
) -> None:
    for name in names or LAYERS[layer]["order"]:
        scanned = build_table(layer, name, database, prefix)
        table = LAYERS[layer]["table"].format(name=name)
        print(f"OK  {table}  ({scanned / 1024**2:,.1f} MB scanned)")
