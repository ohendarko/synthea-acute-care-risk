import pytest

from acr import athena


class FakeAthena:
    def __init__(self, state, reason="", rows=()):
        self.state, self.reason, self.rows, self.calls = state, reason, list(rows), {}

    def start_query_execution(self, **kwargs):
        self.calls = kwargs
        return {"QueryExecutionId": "q1"}

    def get_query_execution(self, QueryExecutionId):
        return {
            "QueryExecution": {
                "Status": {"State": self.state, "StateChangeReason": self.reason},
                "Statistics": {"DataScannedInBytes": 2048},
                "StatementType": "DML",
            }
        }

    def get_paginator(self, name):
        return self

    def paginate(self, QueryExecutionId):
        rows = [{"Data": [{"VarCharValue": v} for v in row]} for row in self.rows]
        yield {"ResultSet": {"Rows": rows}}


def test_render_fills_placeholders_and_strips_semicolon(monkeypatch):
    monkeypatch.setattr(athena, "stack_output", lambda key: "my-bucket")
    sql = "SELECT 's3://${DATA_BUCKET}/${PREFIX}raw/' ;\n"
    assert athena.render(sql, prefix="test/") == "SELECT 's3://my-bucket/test/raw/' "


def test_successful_query_returns_rows_and_uses_workgroup(monkeypatch):
    fake = FakeAthena("SUCCEEDED", rows=[["n"], ["42"]])
    monkeypatch.setattr(athena.boto3, "client", lambda service: fake)
    result = athena.run_query("SELECT 42 AS n")
    assert result.rows == [["n"], ["42"]]
    assert result.bytes_scanned == 2048
    assert fake.calls["WorkGroup"] == "acr"


def test_failed_query_raises_with_athena_reason(monkeypatch):
    fake = FakeAthena("FAILED", reason="SYNTAX_ERROR: line 1")
    monkeypatch.setattr(athena.boto3, "client", lambda service: fake)
    with pytest.raises(RuntimeError, match="SYNTAX_ERROR"):
        athena.run_query("SELEC 1")
