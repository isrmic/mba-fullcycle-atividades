import os
from typing import Any
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langchain_postgres import PGVector

load_dotenv()

DEFAULT_EMBEDDING_MODEL = "models/gemini-embedding-001"
DEFAULT_LLM_MODEL = "gemini-2.5-flash"
FALLBACK_ANSWER = "Não tenho informações necessárias para responder sua pergunta."

PROMPT_TEMPLATE = """
CONTEXTO:
{contexto}

REGRAS:
- Responda somente com base no CONTEXTO.
- Se a informação não estiver explicitamente no CONTEXTO, responda:
  "Não tenho informações necessárias para responder sua pergunta."
- Nunca invente ou use conhecimento externo.
- Nunca produza opiniões ou interpretações além do que está escrito.

EXEMPLOS DE PERGUNTAS FORA DO CONTEXTO:
Pergunta: "Qual é a capital da França?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Quantos clientes temos em 2024?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

Pergunta: "Você acha isso bom ou ruim?"
Resposta: "Não tenho informações necessárias para responder sua pergunta."

PERGUNTA DO USUÁRIO:
{pergunta}

RESPONDA A "PERGUNTA DO USUÁRIO"
"""


def _get_required_env(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Variável de ambiente obrigatória não definida: {name}")
    return value


def _build_components():
    _get_required_env("GOOGLE_API_KEY")
    database_url = _get_required_env("DATABASE_URL")
    collection_name = _get_required_env("PG_VECTOR_COLLECTION_NAME")
    embedding_model = os.getenv("GOOGLE_EMBEDDING_MODEL") or DEFAULT_EMBEDDING_MODEL
    llm_model = os.getenv("GOOGLE_LLM_MODEL") or DEFAULT_LLM_MODEL

    embeddings = GoogleGenerativeAIEmbeddings(model=embedding_model)
    vector_store = PGVector(
        embeddings=embeddings,
        collection_name=collection_name,
        connection=database_url,
        use_jsonb=True,
    )
    llm = ChatGoogleGenerativeAI(model=llm_model, temperature=0)
    return vector_store, llm


def _run_rag(vector_store: PGVector, llm: ChatGoogleGenerativeAI, user_question: str) -> dict[str, Any]:
    results = vector_store.similarity_search_with_score(user_question, k=10)
    if not results:
        return {"answer": FALLBACK_ANSWER, "sources": []}

    contexto = "\n\n---\n\n".join(doc.page_content.strip() for doc, _score in results)
    prompt = PROMPT_TEMPLATE.format(contexto=contexto, pergunta=user_question)
    response = llm.invoke(prompt)

    answer = response.content.strip() if isinstance(response.content, str) else str(response.content).strip()
    sources = [
        {
            "page": (doc.metadata.get("page") + 1) if isinstance(doc.metadata.get("page"), int) else None,
            "source": doc.metadata.get("source"),
            "score": round(float(score), 4),
            "preview": doc.page_content.strip()[:260],
        }
        for doc, score in results
    ]
    return {"answer": answer, "sources": sources}


def search_prompt(question=None):
    try:
        vector_store, llm = _build_components()
    except Exception as exc:
        print(f"Erro ao inicializar busca semântica: {exc}")
        return None

    def ask(user_question: str) -> str:
        return _run_rag(vector_store, llm, user_question)["answer"]

    if question is not None:
        return ask(question)

    return ask


def build_search_with_sources():
    vector_store, llm = _build_components()

    def ask_with_sources(user_question: str) -> dict[str, Any]:
        return _run_rag(vector_store, llm, user_question)

    return ask_with_sources
