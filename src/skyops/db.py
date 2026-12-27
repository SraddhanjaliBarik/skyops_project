import os
import time

from databricks.sdk import WorkspaceClient
from databricks.sdk.service.sql import StatementParameterListItem, StatementState
from databricks.vector_search.client import VectorSearchClient

from skyops.config import cfg

_w = None


def ws() -> WorkspaceClient:
    global _w
    if _w is None:
        _w = WorkspaceClient()
    return _w


def vs_client() -> VectorSearchClient:
    return VectorSearchClient(workspace_url=os.environ["DATABRICKS_HOST"],
                              personal_access_token=os.environ["DATABRICKS_TOKEN"],
                              disable_notice=True)


def warehouse_id() -> str:
    if cfg.warehouse_id:
        return cfg.warehouse_id
    return next(iter(ws().warehouses.list())).id


def sql(stmt: str, **params) -> list:
    """Parameterized SQL. User input goes in params, never into the statement text."""
    w = ws()
    r = w.statement_execution.execute_statement(
        warehouse_id=warehouse_id(), statement=stmt, wait_timeout="50s",
        parameters=[StatementParameterListItem(name=k, value=str(v)) for k, v in params.items()] or None)
    while r.status.state in (StatementState.PENDING, StatementState.RUNNING):
        time.sleep(2)
        r = w.statement_execution.get_statement(r.statement_id)
    if r.status.state != StatementState.SUCCEEDED:
        raise RuntimeError(f"SQL failed: {r.status.error}")
    if not (r.manifest and r.result and r.result.data_array):
        return []
    cols = [c.name for c in r.manifest.schema.columns]
    return [dict(zip(cols, row)) for row in r.result.data_array]