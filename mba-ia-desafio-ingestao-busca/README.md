# Ingestão e Busca Semântica com LangChain e Postgres

Projeto desenvolvido para o desafio do módulo **Introdução ao LangChain** (MBA Engenharia de Software com IA — Full Cycle).

A aplicação implementa um pipeline **RAG (Retrieval-Augmented Generation)** completo em Python:
1. **Ingestão (`src/ingest.py`)**: lê um arquivo PDF (padrão `document.pdf`, ou enviado via upload na interface web), divide o conteúdo em chunks de `1000` caracteres com overlap de `150`, gera os embeddings via **Google Gemini** e armazena os vetores no **PostgreSQL com extensão `pgVector`**.
2. **Busca e Chat (`src/search.py` + `src/chat.py`)**: recebe perguntas, busca os **10 trechos mais similares** (`k=10`) no banco vetorial, monta o prompt obrigatório com o contexto recuperado e consulta a LLM para responder **exclusivamente** com base no PDF.
3. **Interface Web Opcional (`src/web.py` + `src/static/index.html`)**: alternativa complementar estilizada com **upload de PDF (com fallback automático para `document.pdf`)**, status ao vivo do `pgVector`, chat no navegador e visualização das fontes recuperadas (`k=10`).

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
├── run.ps1               # Inicializador interativo (Windows PowerShell)
├── run.bat               # Inicializador interativo (Windows CMD)
├── run.sh                # Inicializador interativo (Linux / macOS)
├── src/
│   ├── ingest.py         # Script de ingestão do PDF
│   ├── search.py         # Script de busca vetorial (k=10) e chamada à LLM
│   ├── chat.py           # Interface CLI obrigatória
│   ├── web.py            # Servidor FastAPI opcional da interface web
│   └── static/
│       └── index.html    # Interface web estilizada (upload + chat)
├── document.pdf          # PDF base padrão para ingestão
├── PLANEJAMENTO.md       # Planejamento e entendimento do desafio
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

## Como Executar (Escolha do Avaliador)

### Opção A — Inicializador Automático (CLI, Web ou Ambos)

Os scripts abaixo exibem um menu para escolher entre **CLI obrigatório**, **Interface Web complementar** ou **Ambos**:

- **Windows (PowerShell):**
  ```powershell
  .\run.ps1            # Menu interativo
  .\run.ps1 cli        # Apenas CLI obrigatório
  .\run.ps1 web        # Apenas Interface Web
  .\run.ps1 both       # Interface Web + CLI
  ```
- **Windows (CMD / duplo clique):**
  ```cmd
  run.bat
  run.bat cli
  run.bat web
  run.bat both
  ```
- **Linux / macOS:**
  ```bash
  chmod +x run.sh
  ./run.sh             # Menu interativo
  ./run.sh cli         # Apenas CLI obrigatório
  ./run.sh web         # Apenas Interface Web
  ./run.sh both        # Interface Web + CLI
  ```

### Opção B — Execução Manual (Ordem Obrigatória do Desafio)

1. Subir o banco de dados PostgreSQL + pgVector:
   ```bash
   docker compose up -d
   ```
2. Executar a ingestão do PDF:
   ```bash
   python src/ingest.py
   ```
3. Rodar o chat via CLI:
   ```bash
   python src/chat.py
   ```

*(Para iniciar apenas a interface web manualmente, rode `python src/web.py` e acesse `http://127.0.0.1:8000`.)*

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

## Recursos da Interface Web Opcional

- Upload de qualquer arquivo `.pdf` (com limite de 30 MB) via arrastar-e-soltar ou seleção de arquivo.
- Botão de **fallback automático para o `document.pdf` padrão**.
- Indicadores de status ao vivo do **pgVector** (chunks indexados e documento ativo) e da **Gemini API**.
- Chat estilizado com sugestões rápidas de perguntas (dentro e fora do contexto).
- Painel expansível com os **10 trechos recuperados do `pgVector`** (página, distância e prévia do texto) em cada resposta.

## Observações de Implementação

- A ingestão via CLI utiliza IDs determinísticos (`doc-0`, `doc-1`, ...) ao chamar `add_documents`, evitando duplicação de chunks em reexecuções.
- Na interface web, ao enviar um novo PDF a collection é substituída (`pre_delete_collection=True`) para evitar mistura de chunks entre documentos diferentes.
- A busca utiliza `similarity_search_with_score(query, k=10)` e o prompt obrigatório literal com `temperature=0` para minimizar alucinações.
