import os
from pathlib import Path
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


def _resolve_pdf_path(pdf_path_str: str) -> Path:
    pdf_path = Path(pdf_path_str)
    if not pdf_path.is_absolute():
        project_root = Path(__file__).resolve().parent.parent
        candidate = project_root / pdf_path
        if candidate.exists():
            return candidate
    return pdf_path


def ingest_pdf() -> None:
    _get_required_env("GOOGLE_API_KEY")
    database_url = _get_required_env("DATABASE_URL")
    collection_name = _get_required_env("PG_VECTOR_COLLECTION_NAME")
    pdf_path_str = _get_required_env("PDF_PATH")
    embedding_model = os.getenv("GOOGLE_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL

    pdf_path = _resolve_pdf_path(pdf_path_str)
    if not pdf_path.exists():
        raise FileNotFoundError(f"Arquivo PDF não encontrado: {pdf_path}")

    print(f"Carregando PDF: {pdf_path}")
    loader = PyPDFLoader(str(pdf_path))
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
        return

    enriched = [
        Document(
            page_content=doc.page_content,
            metadata={k: v for k, v in doc.metadata.items() if v not in ("", None)},
        )
        for doc in splits
    ]
    ids = [f"doc-{i}" for i in range(len(enriched))]

    print(f"Chunks gerados: {len(enriched)} (chunk_size=1000, chunk_overlap=150)")
    print(f"Gerando embeddings com modelo: {embedding_model}")

    embeddings = GoogleGenerativeAIEmbeddings(model=embedding_model)
    vector_store = PGVector(
        embeddings=embeddings,
        collection_name=collection_name,
        connection=database_url,
        use_jsonb=True,
    )

    vector_store.add_documents(documents=enriched, ids=ids)
    print(
        f"Ingestão concluída com sucesso! {len(enriched)} chunks salvos na collection '{collection_name}'."
    )


if __name__ == "__main__":
    ingest_pdf()
