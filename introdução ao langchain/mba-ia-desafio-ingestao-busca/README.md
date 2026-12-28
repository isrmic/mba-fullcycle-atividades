# Ingestão e Busca Semântica com LangChain e Postgres

Projeto desenvolvido para o desafio do módulo **Introdução ao LangChain** (MBA Engenharia de Software com IA — Full Cycle).

A aplicação implementa um pipeline **RAG (Retrieval-Augmented Generation)** completo em Python:
1. **Ingestão (`src/ingest.py`)**: lê o arquivo PDF (`document.pdf`), divide o conteúdo em chunks de `1000` caracteres com overlap de `150`, gera os embeddings via **Google Gemini** e armazena os vetores no **PostgreSQL com extensão `pgVector`**.
2. **Busca e Chat CLI (`src/search.py` + `src/chat.py`)**: recebe perguntas pelo terminal, busca os **10 trechos mais similares** (`k=10`) no banco vetorial, monta o prompt obrigatório com o contexto recuperado e consulta a LLM para responder **exclusivamente** com base no PDF.

## Modelos Utilizados (Google Gemini)

- **Embeddings:** `models/gemini-embedding-001` (configurável via `GOOGLE_EMBEDDING_MODEL`)
- **LLM:** `gemini-2.5-flash` (configurável via `GOOGLE_LLM_MODEL`, executado com `temperature=0`)

> **Atenção sobre troca de modelo de embeddings:** modelos diferentes geram vetores com dimensões diferentes. Se você alterar `GOOGLE_EMBEDDING_MODEL` após uma ingestão, apague o volume do banco e refaça a ingestão do zero:
> ```bash
> docker compose down -v
> docker compose up -d
> python src/ingest.py
> ```

## Estrutura do Projeto

```text
├── docker-compose.yml    # PostgreSQL 17 + pgVector
├── requirements.txt      # Dependências Python
├── .env.example          # Template das variáveis de ambiente
├── .gitignore            # Ignora venv/, .env e cache Python
├── src/
│   ├── ingest.py         # Script de ingestão do PDF
│   ├── search.py         # Script de busca vetorial (k=10) e chamada à LLM
│   └── chat.py           # Interface CLI interativa
├── document.pdf          # PDF base para ingestão
└── README.md             # Instruções de execução
```

## Pré-requisitos

- **Python 3.10+**
- **Docker** e **Docker Compose**
- Uma **API Key do Google Gemini** (criada no [Google AI Studio](https://aistudio.google.com/))

## Configuração do Ambiente

### 1. Criar e ativar o ambiente virtual

**Windows (PowerShell):**
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 3. Configurar as variáveis de ambiente

Copie `.env.example` para `.env` e preencha sua `GOOGLE_API_KEY`:

**Windows (PowerShell):**
```powershell
Copy-Item .env.example .env
```

**Linux / macOS:**
```bash
cp .env.example .env
```

Exemplo de `.env`:
```env
GOOGLE_API_KEY=sua_chave_aqui
GOOGLE_EMBEDDING_MODEL=models/gemini-embedding-001
GOOGLE_LLM_MODEL=gemini-2.5-flash

DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/rag
PG_VECTOR_COLLECTION_NAME=pdf_documents
PDF_PATH=document.pdf
```

## Ordem de Execução

### 1. Subir o banco de dados PostgreSQL + pgVector

```bash
docker compose up -d
```

### 2. Executar a ingestão do PDF

```bash
python src/ingest.py
```

### 3. Iniciar o chat via CLI

```bash
python src/chat.py
```

Para encerrar o chat, digite `sair`, `exit`, `quit` ou pressione `Ctrl+C`.

## Exemplos de Uso no CLI

**Pergunta dentro do contexto do PDF:**
```text
PERGUNTA: Qual o faturamento da Alfa Agronegócio Indústria?
RESPOSTA: O faturamento da Alfa Agronegócio Indústria é de R$ 85.675.568,77.
```

**Pergunta fora do contexto:**
```text
PERGUNTA: Quantos clientes temos em 2024?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

```text
PERGUNTA: Qual é a capital da França?
RESPOSTA: Não tenho informações necessárias para responder sua pergunta.
```

## Observações de Implementação

- A ingestão utiliza IDs determinísticos (`doc-0`, `doc-1`, ...) ao chamar `add_documents`, evitando duplicação de chunks em caso de reexecução sobre o mesmo PDF.
- A busca utiliza `similarity_search_with_score(query, k=10)` e o prompt obrigatório literal com `temperature=0` para minimizar alucinações.
