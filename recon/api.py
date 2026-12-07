from typing import Annotated
from uuid import UUID

from fastapi import FastAPI, HTTPException, Query

from .models import Trace, TraceSummary
from .runtime import store

app = FastAPI(title="Recon traces")


@app.get("/api/traces")
def recent_traces(limit: Annotated[int, Query(ge=1, le=100)] = 30) -> list[TraceSummary]:
    return store().recent(limit)


@app.get("/api/traces/{trace_id}")
def trace_detail(trace_id: UUID) -> Trace:
    trace = store().read(str(trace_id))
    if trace is None:
        raise HTTPException(status_code=404, detail="Trace not found")
    return trace
