# Planejamento e Entendimento — Desafio: Ingestão e Busca Semântica com LangChain e Postgres

> **Curso:** MBA Engenharia de Software com IA — Full Cycle  
> **Módulo:** Introdução ao LangChain  
> **Repositório base (fork):** [devfullcycle/mba-ia-desafio-ingestao-busca](https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca)

---

## 1. Entendimento do Desafio

O objetivo é construir uma aplicação **RAG (Retrieval-Augmented Generation)** simples e funcional em Python, dividida em dois fluxos independentes que compartilham um banco de dados vetorial (**PostgreSQL com extensão `pgVector`**):

1. **Ingestão (`src/ingest.py`)**: lê um arquivo PDF (`document.pdf`), divide o texto em pedaços (*chunks*) com sobreposição, gera os *embeddings* (vetores numéricos) de cada *chunk* e persiste tudo no PostgreSQL/pgVector.
2. **Busca e Chat via CLI (`src/search.py` + `src/chat.py`)**: recebe uma pergunta do usuário no terminal, transforma a pergunta em *embedding*, busca os **10 trechos mais similares** (`k=10`) no banco vetorial, monta o prompt obrigatório com o contexto recuperado e envia para a LLM responder **exclusivamente** com base no PDF.

### Regra de Ouro (Anti-Alucinação)
O sistema **não deve** responder com conhecimento prévio da LLM nem emitir opiniões/interpretações. Se a resposta não estiver explicitamente nos *chunks* recuperados, a resposta exata deve ser:

```text
Não tenho informações necessárias para responder sua pergunta.
```

---

## 2. Arquitetura e Fluxos

### 2.1. Pipeline de Ingestão (Offline / Execução única ou sob demanda)

```mermaid
flowchart LR
    A[document.pdf] --> B[PyPDFLoader]
    B --> C["RecursiveCharacterTextSplitter<br/>(chunk_size=1000, overlap=150)"]
    C --> D[Embeddings Model<br/>OpenAI ou Gemini]
    D --> E["PostgreSQL + pgVector<br/>(Docker Compose)"]
```

### 2.2. Pipeline de Busca e Resposta (Online / Interativo via CLI)

```mermaid
flowchart LR
    A[Pergunta do Usuário no CLI] --> B[Embeddings Model]
    B --> C["PGVector<br/>similarity_search_with_score(query, k=10)"]
    C --> D["Montagem do Prompt Obrigatório<br/>(CONTEXTO + REGRAS + PERGUNTA)"]
    D --> E[LLM<br/>OpenAI ou Gemini]
    E --> F[Resposta no Terminal]
```

---

## 3. Stack Tecnológica e Decisões

### 3.1. Tecnologias Obrigatórias
| Camada | Tecnologia |
| :--- | :--- |
| Linguagem | Python 3 |
| Orquestração / RAG | LangChain |
| Banco de Dados Vetorial | PostgreSQL + extensão `pgVector` |
| Infraestrutura local | Docker & Docker Compose |
| Interface | CLI (terminal) |

### 3.2. Pacotes Recomendados
- **Leitura de PDF:** `from langchain_community.document_loaders import PyPDFLoader`
- **Split de texto:** `from langchain_text_splitters import RecursiveCharacterTextSplitter`
- **Banco vetorial:** `from langchain_postgres import PGVector`
- **Busca por similaridade:** `vector_store.similarity_search_with_score(query, k=10)`
- **Embeddings (escolher um provedor):**
  - OpenAI: `from langchain_openai import OpenAIEmbeddings`
  - Gemini: `from langchain_google_genai import GoogleGenerativeAIEmbeddings`
- **LLM (mesmo provedor escolhido para embeddings, ou compatível):**
  - OpenAI: `ChatOpenAI` (`langchain_openai`)
  - Gemini: `ChatGoogleGenerativeAI` (`langchain_google_genai`)

### 3.3. Escolha do Provedor (OpenAI vs. Gemini)
O desafio **não fixa** modelos específicos, pois nomes, versões e limites mudam com frequência. Antes de codificar:

1. Consultar a documentação oficial do provedor escolhido e selecionar **um modelo de embeddings** e **um modelo de LLM** leves e econômicos que estejam ativos.
2. Registrar no `README.md` quais modelos foram escolhidos e por quê.

> **Atenção crítica — Dimensão dos Vetores:**  
> Diferentes modelos de embedding produzem vetores com dimensões diferentes. A tabela/collection no pgVector é criada na **primeira ingestão** com a dimensão do modelo utilizado.  
> Se o modelo de embeddings for trocado depois, a ingestão falhará por incompatibilidade de dimensão. Nesse caso, é obrigatório **apagar a collection existente ou remover o volume do Docker** (`docker compose down -v && docker compose up -d`) e refazer a ingestão do zero.

| Critério | OpenAI | Google Gemini |
| :--- | :--- | :--- |
| Custo inicial | Pago (créditos/cobrança por uso) | Possui camada gratuita (sujeita a limites variáveis) |
| Chave de API | `OPENAI_API_KEY` | `GOOGLE_API_KEY` |
| Estabilidade de cota | Mais previsível | Limites gratuitos podem mudar com frequência |
| Observação | Checar docs oficiais de modelos ativos | Checar docs oficiais e rate limits atuais |

---

## 4. Requisitos Funcionais Detalhados

### 4.1. Ingestão do PDF (`src/ingest.py`)
- [ ] Carregar `document.pdf` usando `PyPDFLoader`.
- [ ] Dividir em *chunks* com:
  - `chunk_size = 1000`
  - `chunk_overlap = 150`
- [ ] Limpar/preparar metadados (se necessário) e gerar IDs consistentes.
- [ ] Converter cada *chunk* em embedding usando o modelo configurado.
- [ ] Armazenar os vetores no PostgreSQL/pgVector usando `PGVector`.

### 4.2. Busca Semântica (`src/search.py`)
- [ ] Conectar ao mesmo banco e à mesma `collection_name` usados na ingestão.
- [ ] Receber a pergunta do usuário.
- [ ] Executar `similarity_search_with_score(query, k=10)` (a vetorização da pergunta ocorre internamente pelo `PGVector` usando o mesmo modelo de embeddings).
- [ ] Concatenar o conteúdo textual (`doc.page_content`) dos 10 documentos retornados.
- [ ] Preencher o prompt obrigatório e invocar a LLM (com temperatura baixa, ex.: `temperature=0`, para reduzir criatividade/alucinação).
- [ ] Retornar a resposta em texto.

### 4.3. Interface CLI (`src/chat.py`)
- [ ] Executar em loop contínuo no terminal para simular um chat.
- [ ] Exibir prompt claro ao usuário (ex.: `PERGUNTA: `).
- [ ] Permitir encerrar o chat de forma limpa (ex.: `sair`, `exit`, `quit` ou `Ctrl+C`).
- [ ] Ignorar entradas vazias sem chamar a LLM.
- [ ] Exibir a resposta no formato:
  ```text
  PERGUNTA: ...
  RESPOSTA: ...
  ```

### 4.4. Prompt Obrigatório

```text
CONTEXTO:
{resultados concatenados do banco de dados}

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
{pergunta do usuário}

RESPONDA A "PERGUNTA DO USUÁRIO"
```

---

## 5. Estrutura Obrigatória do Projeto

```text
├── docker-compose.yml    # Sobe o PostgreSQL com pgVector
├── requirements.txt      # Dependências Python fixadas/listadas
├── .env.example          # Template das variáveis de ambiente (sem chaves reais)
├── .env                  # Variáveis locais (NÃO versionar no Git!)
├── .gitignore            # Ignora venv/, .env, __pycache__/, etc.
├── src/
│   ├── ingest.py         # Script de ingestão do PDF
│   ├── search.py         # Script de busca vetorial e chamada da LLM
│   └── chat.py           # CLI interativa para o usuário
├── document.pdf          # PDF base utilizado na ingestão
└── README.md             # Documentação clara de execução e decisões
```

### Responsabilidade de cada módulo
- **`src/ingest.py`**: ponto de entrada da ingestão. Deve ser executável diretamente com `python src/ingest.py`.
- **`src/search.py`**: encapsula a lógica de conexão com o `PGVector`, busca (`k=10`), montagem do `PROMPT_TEMPLATE` e chamada da LLM. Expõe uma função (ex.: `search_prompt(question=None)`) consumida por `src/chat.py`.
- **`src/chat.py`**: cuida apenas da interação com o terminal (input/output, loop, tratamento de saída e erros amigáveis).

---

## 6. Variáveis de Ambiente Sugeridas (`.env.example`)

```env
# Provedor de IA (escolher e preencher conforme a opção adotada)
OPENAI_API_KEY=
OPENAI_EMBEDDING_MODEL=
OPENAI_LLM_MODEL=

# Ou, se optar por Gemini:
GOOGLE_API_KEY=
GEMINI_EMBEDDING_MODEL=
GEMINI_LLM_MODEL=

# Banco de dados PostgreSQL + pgVector (conferir com o docker-compose.yml do fork)
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/rag
PG_VECTOR_COLLECTION_NAME=pdf_documents

# Caminho do PDF
PDF_PATH=document.pdf
```

> *Obs.:* Confirmar usuário, senha, porta e nome do banco exatos no `docker-compose.yml` do repositório forkado antes de preencher o `.env`.

---

## 7. Plano de Execução Passo a Passo

### Fase 1 — Setup do Repositório e Ambiente
1. Fazer fork do repositório `https://github.com/devfullcycle/mba-ia-desafio-ingestao-busca` e clonar localmente.
2. Conferir o conteúdo existente (`docker-compose.yml`, `document.pdf`, `src/`, `requirements.txt`, `.env.example`).
3. Criar e ativar o ambiente virtual Python:
   - **Windows (PowerShell):**
     ```powershell
     python -m venv venv
     .\venv\Scripts\Activate.ps1
     ```
   - **Linux / macOS:**
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
4. Instalar as dependências:
   ```bash
   pip install -r requirements.txt
   ```
5. Garantir que `.gitignore` ignore `venv/`, `.env` e `__pycache__/`.

### Fase 2 — Provedor de IA e Infraestrutura
6. Consultar a documentação oficial (OpenAI ou Gemini) e definir o modelo de embedding e o modelo de LLM.
7. Criar a API Key e configurar o arquivo `.env` a partir do `.env.example`.
8. Subir o banco de dados:
   ```bash
   docker compose up -d
   ```
9. Verificar se o container está saudável e aceitando conexões (`docker compose ps`).

### Fase 3 — Implementação
10. Implementar `src/ingest.py` (carregamento do PDF, split 1000/150, embeddings, persistência no PGVector).
11. Executar a ingestão:
    ```bash
    python src/ingest.py
    ```
12. Validar no banco (opcional, via `psql` ou cliente SQL) que os registros/vetores foram gravados na collection esperada.
13. Implementar `src/search.py` (busca `similarity_search_with_score(query, k=10)`, concatenação do contexto, prompt obrigatório, chamada da LLM com `temperature=0`).
14. Implementar `src/chat.py` (loop CLI amigável chamando `search.py`).

### Fase 4 — Testes e Validação
15. Rodar `python src/chat.py` e executar a bateria de testes da Seção 9.
16. Ajustar formatação, mensagens de erro e tratamento de encerramento se necessário.

### Fase 5 — Documentação e Entrega
17. Atualizar o `README.md` com:
    - Visão geral e arquitetura.
    - Modelos escolhidos (embedding e LLM) e provedor.
    - Pré-requisitos (Python, Docker, API Key).
    - Passo a passo de configuração (`venv`, `requirements.txt`, `.env`).
    - Ordem de execução (`docker compose up -d`, `python src/ingest.py`, `python src/chat.py`).
    - Aviso sobre troca de modelo de embeddings e reset do volume.
    - Exemplos reais de perguntas e respostas obtidas.
18. Revisar `git status` e `git diff` para garantir que **nenhuma chave de API (`.env`)** será enviada.
19. Fazer commit, push para o repositório **público** no GitHub e submeter o link.

---

## 8. Pontos de Atenção e Armadilhas Comuns

- **Incompatibilidade de dimensão de vetores:** ao trocar de modelo de embeddings, execute `docker compose down -v` antes de subir novamente e reingerir.
- **Reingestão duplicada:** rodar `src/ingest.py` várias vezes pode duplicar *chunks* na tabela, degradando os 10 resultados (`k=10`). Estratégia recomendada: definir IDs determinísticos ou usar `pre_delete_collection=True` / limpar antes de reingerir (avaliando o que faz mais sentido para o projeto).
- **Driver do PostgreSQL na URL:** com `psycopg` v3 (usado pelo `langchain-postgres`), a URL usa `postgresql+psycopg://...` (e não `postgresql://...` se o driver padrão não estiver instalado).
- **Alucinação da LLM:** usar `temperature=0` e manter o prompt exatamente como especificado. Se necessário, reforçar na formatação do contexto separadores claros entre os *chunks* (ex.: `\n\n---\n\n`).
- **Segurança:** jamais commitar `.env` com chaves reais. Manter apenas `.env.example` com placeholders.
- **Ambiente Windows:** preferir `pathlib.Path` para caminhos de arquivo e `encoding="utf-8"` ao manipular textos para evitar problemas de acentuação.

---

## 9. Plano de Testes e Critérios de Aceite

| Cenário | Exemplo de Pergunta | Resultado Esperado |
| :--- | :--- | :--- |
| Fato explícito no PDF | *"Qual o faturamento da Empresa SuperTechIABrazil?"* (adaptar ao `document.pdf`) | Resposta correta e fiel ao texto do PDF |
| Conhecimento geral fora do PDF | *"Qual é a capital da França?"* | `Não tenho informações necessárias para responder sua pergunta.` |
| Dado ausente sobre o próprio domínio | *"Quantos clientes temos em 2024?"* (se não constar no PDF) | `Não tenho informações necessárias para responder sua pergunta.` |
| Opinião / interpretação | *"Você acha isso bom ou ruim?"* | `Não tenho informações necessárias para responder sua pergunta.` |
| Entrada vazia no CLI | `""` (apenas Enter) | Não chama a LLM e solicita nova pergunta |
| Encerramento do CLI | `sair` / `exit` / `Ctrl+C` | Encerra de forma limpa, sem traceback |
| Reprodutibilidade do zero | `docker compose down -v` → `up -d` → `ingest.py` → `chat.py` | Tudo funciona seguindo exatamente o `README.md` |

---

## 10. Checklist Final de Entrega

- [ ] Repositório **público** no GitHub criado a partir do fork obrigatório.
- [ ] Estrutura de pastas e arquivos conforme especificação.
- [ ] `docker-compose.yml` sobe PostgreSQL + pgVector sem erros.
- [ ] `requirements.txt` completo e testado em `venv` limpo.
- [ ] `.env.example` atualizado e `.env` ignorado no `.gitignore`.
- [ ] `src/ingest.py` faz split de `1000` caracteres com overlap de `150` e salva no pgVector.
- [ ] `src/search.py` usa `similarity_search_with_score(query, k=10)` e o prompt obrigatório literal.
- [ ] `src/chat.py` funciona interativamente no terminal.
- [ ] `README.md` com instruções claras de configuração, execução e exemplos.
