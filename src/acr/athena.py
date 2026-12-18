"""Run SQL on Athena through the project's workgroup.

SQL files may contain ${DATA_BUCKET} and ${PREFIX}. DATA_BUCKET comes from the AcrStorage
stack outputs; PREFIX is empty in production and "test/" for integration tests.
"""

import time
from dataclasses import dataclass, field
from functools import lru_cache
from string import Template

import boto3

WORKGROUP = "acr"
DATABASE = "acr"
STACK = "AcrStorage"


@dataclass
class QueryResult:
    query_id: str
    bytes_scanned: int
    rows: list[list[str]] = field(default_factory=list)


@lru_cache
def stack_output(key: str, stack: str = STACK) -> str:
    stacks = boto3.client("cloudformation").describe_stacks(StackName=stack)["Stacks"]
    return next(o["OutputValue"] for o in stacks[0]["Outputs"] if o["OutputKey"] == key)


def render(sql: str, prefix: str = "") -> str:
    """Fill placeholders and strip the trailing semicolon Athena does not want."""
    filled = Template(sql).safe_substitute(
        DATA_BUCKET=stack_output("DataBucketName"),
        PREFIX=prefix,
    )
    return filled.strip().rstrip(";")


def run_query(sql: str, database: str = DATABASE, workgroup: str = WORKGROUP) -> QueryResult:
    """Run one statement, wait for it, and return its rows (if any)."""
    client = boto3.client("athena")
    qid = client.start_query_execution(
        QueryString=sql,
        QueryExecutionContext={"Database": database},
        WorkGroup=workgroup,
    )["QueryExecutionId"]

    while True:
        info = client.get_query_execution(QueryExecutionId=qid)["QueryExecution"]
        state = info["Status"]["State"]
        if state in ("SUCCEEDED", "FAILED", "CANCELLED"):
            break
        time.sleep(1)

    if state != "SUCCEEDED":
        reason = info["Status"].get("StateChangeReason", "no reason given")
        raise RuntimeError(f"Athena query {qid} {state}: {reason}")

    result = QueryResult(qid, info.get("Statistics", {}).get("DataScannedInBytes", 0))
    if info.get("StatementType") == "DML":
        for page in client.get_paginator("get_query_results").paginate(QueryExecutionId=qid):
            for row in page["ResultSet"]["Rows"]:
                result.rows.append([cell.get("VarCharValue", "") for cell in row["Data"]])
    return result
