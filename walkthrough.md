# Enterprise AI Architect: The Ultimate Interview Guide

To pass an interview at a top-tier company (Google, Microsoft, Meta) for an AI Engineering role, you cannot just say "I used LangChain." You must understand **why** you made every architectural decision, the math behind the concepts, and how data flows through your system.

This guide breaks down your project exactly how a Staff Engineer would explain it in a system design interview.

---

## 1. System Architecture Overview

When an interviewer asks, _"Walk me through the architecture of your project,"_ this is your mental map.

Your system is a **microservices architecture** deployed via Docker. It consists of:

1. **Client Layer**: A React SPA (Single Page Application: A Single Page Application (SPA) is a web application that loads a single HTML page and dynamically updates its content as the user interacts with it. Instead of reloading the entire page from the server for every click, it uses JavaScript and APIs to fetch and render only the changed data.) and Discord/Teams Webhooks.
2. **API Layer**: A Django REST Framework backend handling business logic, authentication, and orchestration.
3. **Storage Layer**: PostgreSQL (relational data like users, session history) and ChromaDB (vector database for unstructured data).
4. **AI Layer**: Local LLM (Llama 3 via Ollama) and an embedding model (`sentence-transformers/all-MiniLM-L6-v2`).

> [!NOTE]
> **Why this stack?** We chose Django over FastAPI because enterprise apps need robust ORMs, admin panels, and built-in auth. We chose local LLMs (Ollama) and local Vector DBs (ChromaDB) to guarantee **data privacy** — a critical requirement when handling sensitive enterprise documents like HR policies.

---

## 2. Infrastructure: Why Docker?

_Interview Question: "Why did you use Docker? What problem does it solve?"_

**The Problem**: "It works on my machine" syndrome. Without Docker, you'd have to install Postgres, install Python, pip install 50 libraries, install Node, install Ollama... and if your versions don't exactly match mine, the app crashes.

**The Solution (Docker)**: Docker uses **containerization**. It bundles the OS, the language (Python/Node), the dependencies, and your code into a single immutable package called an Image.

- **Docker Compose** is the orchestrator. It defines how our containers (Database, Backend, Frontend, Ollama) talk to each other over a private virtual network.
- **In our `docker-compose.yml`**, we define `depends_on`. The backend waits for Postgres to be ready before starting. The frontend talks to the backend via a reverse proxy (defined in Vite).

---

## 3. The Data Ingestion Pipeline (Documents -> Vectors)

_Interview Question: "How do you prepare documents for the LLM? What is chunking?"_

When a user uploads a 50-page Employee Handbook, we cannot feed all 50 pages into the LLM at once due to **Context Window Limits** (the max amount of text an LLM can read at once) and cost/latency.

Here is the exact pipeline in your `backend/documents/` and `backend/embeddings/` code:

1. **Parsing (`parsers.py`)**: We use libraries like `PyPDF2` to extract raw text from files.
2. **Chunking (`chunkers.py`)**: We use a `RecursiveChunker`.
   - _Why Recursive?_ Instead of blindly cutting text every 500 words (which might cut a sentence in half), we try to split by paragraphs (`\n\n`), then sentences, then words.
   - _Token-Aware_: We use `tiktoken` to count actual LLM tokens, not just words.
   - _Overlap_: We use a 50-token overlap between chunks. _Why?_ If a concept spans the boundary between Chunk A and Chunk B, the overlap ensures the context isn't lost.
3. **Embedding (`services.py`)**: We pass the text chunks to `all-MiniLM-L6-v2`. This model converts text into a dense vector (an array of 384 floating-point numbers). These vectors capture the _semantic meaning_ of the text.
4. **Storage (`vector_store.py`)**: We save these vectors in **ChromaDB** alongside the original text and metadata (like page number).

---

## 4. The Retrieval Pipeline (RAG vs TF-IDF)

_Interview Question: "You mentioned transitioning from traditional NLP to RAG. Can you explain the difference?"_

This is the core of your resume. You built both to prove you understand the evolution of search.

### The Baseline: TF-IDF (Term Frequency-Inverse Document Frequency)

In `tfidf_baseline.py`, we implemented traditional lexical search.

- **How it works**: It counts the exact words in the query and looks for exact word matches in the documents.
- **The Math**: It rewards words that appear frequently in a specific document (Term Frequency) but penalizes words that appear frequently across _all_ documents (Inverse Document Frequency - e.g., the word "the").
- **The Flaw**: It only understands _exact keywords_. If you search "sick leave", it won't find a document that says "medical absence".

### The Modern Approach: Semantic Vector Search

In `vector_store.py`, we use Embeddings.

- **How it works**: It compares the _meaning_ of the query to the _meaning_ of the documents.
- **The Math**: We use **Cosine Similarity**. If you picture vectors as arrows pointing in multi-dimensional space, cosine similarity measures the angle between the query arrow and the document arrow. If they point in the same direction, they mean the same thing.
- **The Fix**: Searching "sick leave" will successfully find "medical absence" because the embedding model places those concepts close together in vector space.

---

## 5. The Generation Pipeline (LangChain & Agents)

_Interview Question: "How does your system actually formulate the answer? How does the agent take actions?"_

In `backend/chat/rag_chain.py` and `agents.py`:

**Basic RAG Flow:**

1. User asks: "What is the PTO policy?"
2. We embed the question.
3. ChromaDB returns the top 3 most semantically similar chunks.
4. We inject those chunks into a **Prompt Template**:
   _"Context: {chunks}. Question: {question}. Answer the question using ONLY the context."_
5. The LLM reads the prompt and generates the final answer.

**Advanced Agent Flow (Tool Calling):**
We took it a step further. An Agent uses **ReAct prompting** (Reasoning + Acting).

1. We give the LLM a list of tools in `tools.py` (e.g., `DraftEmailTool`, `CreateTicketTool`).
2. The LLM is instructed: _"If the user asks you to do something, you can output a JSON command to use a tool."_
3. User asks: _"I want to take PTO, can you email my boss?"_
4. The LLM reasons: _"I need to know the PTO policy (Tool: SearchDocs). The policy says 15 days. Now I need to draft an email (Tool: DraftEmail)."_
5. LangChain parses the LLM's request, executes your Python code to draft the email, and feeds the result back to the LLM.

---

## 6. Evaluation: Proving it works

_Interview Question: "How do you know your RAG system is actually good? How do you measure hallucinations?"_

Junior devs say "I read the answers and they looked good." Senior devs build automated evaluation pipelines. In `backend/evaluation/metrics.py`, we implemented programmatic evaluation (inspired by the Ragas framework):

We use an "LLM-as-a-judge" approach. We ask a secondary LLM to evaluate the primary LLM's output.

- **Faithfulness**: We extract all factual claims from the generated answer. We ask the judge LLM: _"Is Claim X explicitly stated in the retrieved context?"_ If yes, 1.0. If no, 0.0. This is how we detect **Hallucinations**.
- **Answer Relevancy**: Does the generated answer actually address the user's question, or did it go on a tangent?
- **Context Precision**: Did the vector database return useful chunks in the top 3, or was the useful chunk buried at rank #10?

We run these metrics against both the TF-IDF pipeline and the Vector RAG pipeline to mathematically prove that Vector RAG reduces hallucinations and improves relevancy.

---

## 7. Typical FAANG Interview Questions for this Project

Practice answering these out loud:

1. **"What happens when your ChromaDB gets too large to fit in memory?"**
   _Answer_: We would migrate from a local embedded ChromaDB to a scalable vector database like Pinecone, Milvus, or pgvector (since we already use Postgres).

2. **"How do you handle updating a document?"**
   _Answer_: In our schema, we use `DocumentVersion`. When a document is updated, we parse and chunk the new version, generate new embeddings, and point the document to the new version. We implemented a soft-delete/cleanup for old version vectors to prevent stale data retrieval.

3. **"Your RAG system is hallucinating. How do you fix it?"**
   _Answer_: I would tackle this in three layers. 1) **Data Layer**: Improve chunking strategy (e.g., semantic chunking instead of recursive) so context isn't fragmented. 2) **Retrieval Layer**: Implement Hybrid Search (combining Vector + TF-IDF) and add a Re-ranker (like Cohere) to put the best chunks at the top. 3) **Generation Layer**: Tighten the system prompt to explicitly state "Respond with 'I don't know' if the context does not contain the answer."

4. **"Why didn't you just fine-tune Llama 3 on the company documents instead of using RAG?"**
   _Answer_: Fine-tuning teaches the model _style_ and _behavior_, but it is terrible for storing _facts_. It's prone to hallucination, impossible to easily update when a policy changes, and provides no source citations. RAG separates the knowledge base (Vector DB) from the reasoning engine (LLM), allowing real-time updates and exact source citations.
