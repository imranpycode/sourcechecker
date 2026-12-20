"""HTTP API and built React website, served together on localhost."""
import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from .checker import check_answer, validate_text, validate_facts, VERSION
from .database import Database

ROOT = Path(__file__).resolve().parents[1]


class DocumentInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    title: str = Field(min_length=1, max_length=200)
    content: str = Field(min_length=1, max_length=50_000)
    required_facts: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("title", "content")
    @classmethod
    def nonblank(cls, value):
        if not value.strip():
            raise ValueError("Must not be blank.")
        return value.strip()

    @field_validator("required_facts")
    @classmethod
    def valid_facts(cls, value):
        return validate_facts(value)


class CheckInput(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    document_id: int = Field(gt=0)
    answer_text: str = Field(min_length=1, max_length=10_000)

    @field_validator("answer_text")
    @classmethod
    def nonblank(cls, value):
        validate_text(value, "Answer", 10_000)
        return value.strip()


def create_app(database_path=None):
    database_url = os.environ.get("DATABASE_URL") if database_path is None else None
    if database_url:
        from .postgres import PostgresDatabase
        db = PostgresDatabase(database_url)
    elif os.environ.get("VERCEL") and database_path is None:
        raise RuntimeError("DATABASE_URL must be configured on Vercel.")
    else:
        db = Database(database_path or os.environ.get("SOURCECHECK_DB", ROOT / "data" / "sourcecheck.db"))

    @asynccontextmanager
    async def lifespan(app):
        db.initialize()
        yield

    app = FastAPI(title="SourceCheck API", version="1.0.0", lifespan=lifespan,
                  description="Local reference-based checking. No external AI services. Verdicts are conservative rule-based estimates.")
    app.state.db = db

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, exc):
        details = [{"field": ".".join(str(x) for x in error["loc"]), "message": error["msg"]} for error in exc.errors()]
        return JSONResponse(status_code=422, content={"error": {"message": "Please check your inputs.", "details": details}})

    @app.exception_handler(HTTPException)
    async def http_error(request, exc):
        return JSONResponse(status_code=exc.status_code, content={"error": {"message": str(exc.detail)}})

    @app.exception_handler(ValueError)
    async def value_error(request, exc):
        return JSONResponse(status_code=422, content={"error": {"message": str(exc)}})

    @app.exception_handler(Exception)
    async def server_error(request, exc):
        logging.getLogger("sourcecheck").error("Request failed", exc_info=exc)
        return JSONResponse(status_code=500, content={"error": {"message": "Something went wrong while saving or checking. Your input is preserved; please retry."}})

    @app.get("/api/health")
    def health():
        return {"status": "ok", "checker_version": VERSION}

    @app.get("/api/examples")
    def examples():
        return json.loads((ROOT / "examples" / "cases.json").read_text(encoding="utf-8"))

    @app.post("/api/documents", status_code=201)
    def create_document(payload: DocumentInput):
        validate_text(payload.content, "Reference", 50_000)
        return db.create_document(payload.title, payload.content, payload.required_facts)

    @app.get("/api/documents/{document_id}")
    def get_document(document_id: int):
        document = db.get_document(document_id)
        if document is None:
            raise HTTPException(404, "Reference document not found.")
        return document

    @app.post("/api/checks", status_code=201)
    def create_check(payload: CheckInput):
        document = get_document(payload.document_id)
        result = check_answer(document["content"], payload.answer_text, [f["fact_text"] for f in document["required_facts"]])
        return db.save_check(payload.document_id, payload.answer_text, result)

    @app.get("/api/checks")
    def list_checks(document_id: Annotated[int | None, Query(gt=0)] = None,
                    limit: Annotated[int, Query(ge=1, le=100)] = 20,
                    offset: Annotated[int, Query(ge=0)] = 0):
        return db.list_checks(document_id, limit, offset)

    @app.get("/api/checks/{check_id}")
    def get_check(check_id: int):
        result = db.get_check(check_id)
        if result is None:
            raise HTTPException(404, "Check not found.")
        return result

    @app.delete("/api/checks/{check_id}", status_code=204)
    def delete_check(check_id: int):
        if not db.delete_check(check_id):
            raise HTTPException(404, "Check not found.")
        return Response(status_code=204)

    dist = ROOT / "frontend" / "dist"
    if (dist / "assets").is_dir():
        app.mount("/assets", StaticFiles(directory=dist / "assets"), name="assets")

    @app.get("/", include_in_schema=False)
    def index():
        if not (dist / "index.html").exists():
            raise HTTPException(503, "Frontend is not built yet. Run python run.py.")
        return FileResponse(dist / "index.html")

    return app


app = create_app()
