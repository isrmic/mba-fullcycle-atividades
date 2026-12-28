import os
from pathlib import Path
from typing import Any, Optional
from dotenv import load_dotenv
from langchain_community.document_loaders import PyPDFLoader
from langchain_core.documents import Document
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()

DEFAULT_EMBEDDING_MODEL = "models/gemini-embedding-001"


def _get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Variável de ambiente obrigatória não definida: {name}")
    return value


def resolve_pdf_path(pdf_path_str: Optional[str] = None) -> Path:
    raw = pdf_path_str or os.getenv("PDF_PATH") or "document.pdf"
    pdf_path = Path(raw)
    if not pdf_path.is_absolute():
        project_root = Path(__file__).resolve().parent.parent
        candidate = project_root / pdf_path
        if candidate.exists():
            return candidate
    return pdf_path


def ingest_pdf(
    pdf_path: Optional[Path | str] = None,
    source_name: Optional[str] = None,
    replace_collection: bool = False,
) -> dict[str, Any]:
    _get_required_env("GOOGLE_API_KEY")
    database_url = _get_required_env("DATABASE_URL")
    collection_name = _get_required_env("PG_VECTOR_COLLECTION_NAME")
    embedding_model = os.getenv("GOOGLE_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL

    target_path = resolve_pdf_path(str(pdf_path) if pdf_path else None)
    if not target_path.exists():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {target_path}")

    display_name = source_name or target_path.name
    print(f"Carregando PDF: {display_name}")
    loader = PyPDFLoader(str(target_path))
    docs = loader.load()
    print(f"Páginas carregadas: {len(docs)}")

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=1000,
        chunk_overlap=150,
        add_start_index=False,
    )
    splits = splitter.split_documents(docs)
    if not splits:
        print("Nenhum conteúdo encontrado para ingestão.")
        return {
            "file_name": display_name,
            "pages": len(docs),
            "chunks": 0,
            "collection": collection_name,
            "embedding_model": embedding_model,
        }

    enriched = []
    for doc in splits:
        metadata = {k: v for k, v in doc.metadata.items() if v not in ("", None)}
        metadata["source"] = display_name
        enriched.append(Document(page_content=doc.page_content, metadata=metadata))

    ids = [f"doc-{i}" for i in range(len(enriched))]

    print(f"Chunks gerados: {len(enriched)} (chunk_size=1000, chunk_overlap=150)")
    print(f"Gerando embeddings com modelo: {embedding_model}")

    embeddings = GoogleGenerativeAIEmbeddings(model=embedding_model)
    vector_store = PGVector(
        embeddings=embeddings,
        collection_name=collection_name,
        connection=database_url,
        use_jsonb=True,
        pre_delete_collection=replace_collection,
    )

    vector_store.add_documents(documents=enriched, ids=ids)
    print(
        f"Ingestão concluída com sucesso! {len(enriched)} chunks salvos na collection '{collection_name}'."
    )
    return {
        "file_name": display_name,
        "pages": len(docs),
        "chunks": len(enriched),
        "collection": collection_name,
        "embedding_model": embedding_model,
    }


if __name__ == "__main__":
    ingest_pdf()
