import os
import sys
import tempfile
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
import psycopg

SRC_DIR = Path(__file__).resolve().parent
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from ingest import DEFAULT_EMBEDDING_MODEL, ingest_pdf, resolve_pdf_path
from search import DEFAULT_LLM_MODEL, build_search_with_sources

load_dotenv()

STATIC_INDEX = SRC_DIR / "static" / "index.html"
MAX_UPLOAD_MB = 30

app = FastAPI(title="RAG Semantic Search — LangChain + pgVector + Gemini")

_last_ingested: dict[str, Optional[str | int]] = {
    "file_name": None,
    "pages": None,
    "chunks": None,
}


class AskRequest(BaseModel):
    question: str


def _inspect_database() -> dict[str, Optional[str | int | bool]]:
    database_url = os.getenv("DATABASE_URL") or ""
    collection_name = os.getenv("PG_VECTOR_COLLECTION_NAME") or "pdf_documents"
    if not database_url:
        return {"connected": False, "chunks": 0, "source": None, "error": "DATABASE_URL não configurada"}

    psycopg_url = database_url.replace("postgresql+psycopg://", "postgresql://", 1)
    try:
        with psycopg.connect(psycopg_url, connect_timeout=2) as conn:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    SELECT COUNT(*), MAX(e.cmetadata->>'source')
                    FROM langchain_pg_embedding e
                    JOIN langchain_pg_collection c ON c.uuid = e.collection_id
                    WHERE c.name = %s
                    """,
                    (collection_name,),
                )
                row = cur.fetchone()
                count = int(row[0]) if row and row[0] is not None else 0
                source = row[1] if row and row[1] else None
                return {"connected": True, "chunks": count, "source": source, "error": None}
    except psycopg.errors.UndefinedTable:
        return {"connected": True, "chunks": 0, "source": None, "error": None}
    except Exception as exc:
        return {"connected": False, "chunks": 0, "source": None, "error": str(exc)}


@app.get("/")
def serve_index():
    if not STATIC_INDEX.exists():
        raise HTTPException(status_code=404, detail="Interface web não encontrada.")
    return FileResponse(STATIC_INDEX)


@app.get("/api/status")
def get_status():
    default_pdf = resolve_pdf_path()
    db_info = _inspect_database()
    return {
        "api_key_configured": bool(os.getenv("GOOGLE_API_KEY")),
        "embedding_model": os.getenv("GOOGLE_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL,
        "llm_model": os.getenv("GOOGLE_LLM_MODEL") or DEFAULT_LLM_MODEL,
        "collection_name": os.getenv("PG_VECTOR_COLLECTION_NAME") or "pdf_documents",
        "default_pdf_exists": default_pdf.exists(),
        "default_pdf_name": default_pdf.name,
        "database_connected": db_info["connected"],
        "database_error": db_info["error"],
        "chunks_in_db": db_info["chunks"],
        "active_source": _last_ingested["file_name"] or db_info["source"],
        "active_pages": _last_ingested["pages"],
    }


@app.post("/api/ingest")
async def ingest_endpoint(file: Optional[UploadFile] = File(default=None)):
    if not os.getenv("GOOGLE_API_KEY"):
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY não configurada no arquivo .env.",
        )

    temp_path: Optional[Path] = None
    try:
        if file is not None and file.filename:
            if not file.filename.lower().endswith(".pdf"):
                raise HTTPException(status_code=400, detail="Envie apenas arquivos com extensão .pdf.")

            content = await file.read()
            if not content:
                raise HTTPException(status_code=400, detail="O arquivo PDF enviado está vazio.")
            if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
                raise HTTPException(
                    status_code=400,
                    detail=f"O arquivo excede o limite de {MAX_UPLOAD_MB} MB.",
                )

            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                tmp.write(content)
                temp_path = Path(tmp.name)

            result = ingest_pdf(
                pdf_path=temp_path,
                source_name=Path(file.filename).name,
                replace_collection=True,
            )
            used_fallback = False
        else:
            default_pdf = resolve_pdf_path()
            if not default_pdf.exists():
                raise HTTPException(
                    status_code=404,
                    detail=f"PDF padrão não encontrado: {default_pdf}",
                )
            result = ingest_pdf(
                pdf_path=default_pdf,
                source_name=default_pdf.name,
                replace_collection=True,
            )
            used_fallback = True

        _last_ingested["file_name"] = result["file_name"]
        _last_ingested["pages"] = result["pages"]
        _last_ingested["chunks"] = result["chunks"]

        return {**result, "used_fallback": used_fallback}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Falha na ingestão: {exc}") from exc
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)


@app.post("/api/ask")
def ask_endpoint(payload: AskRequest):
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Digite uma pergunta antes de enviar.")
    if not os.getenv("GOOGLE_API_KEY"):
        raise HTTPException(
            status_code=400,
            detail="GOOGLE_API_KEY não configurada no arquivo .env.",
        )

    try:
        ask_fn = build_search_with_sources()
        result = ask_fn(question)
        return {
            "question": question,
            "answer": result["answer"],
            "sources": result["sources"],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Falha ao responder a pergunta: {exc}") from exc


if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("WEB_PORT", "8000"))
    print(f"Interface web disponível em: http://127.0.0.1:{port}")
    uvicorn.run("web:app", host="127.0.0.1", port=port, reload=False, app_dir=str(SRC_DIR))
