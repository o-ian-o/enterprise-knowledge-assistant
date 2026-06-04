# Enterprise Knowledge Assistant

A RAG-based AI assistant built for enterprise environments. This system allows employees to chat with company documents (handbooks, IT policies, code docs) securely. It features a complete progression from traditional NLP (TF-IDF) to modern RAG with LangChain Agents that can take actions.

## 🚀 Features

- **Document Processing Pipeline**: Upload PDF, DOCX, TXT, MD. Recursive chunking with token-aware splitting.
- **RAG & Baseline**: Compare traditional TF-IDF keyword search against semantic Vector Search (ChromaDB + sentence-transformers).
- **Agent Tool Calling**: The AI doesn't just answer; it can draft emails, schedule meetings, and create tickets.
- **Evaluation Suite**: Built-in metrics for Faithfulness, Answer Relevancy, and Hallucination Detection (RAGAS-inspired).
- **Multi-Platform**: Beautiful React web interface + Discord/Teams bot integration.
- **Local & Secure**: Uses local embeddings and Ollama LLMs to ensure data never leaves your infrastructure.

## 🏗 Architecture & Tech Stack

- **Frontend**: React 18, Vite, Vanilla CSS (Glassmorphism design)
- **Backend**: Django 5.0, Django REST Framework
- **Database**: PostgreSQL 16 (Users, Sessions, Document Metadata)
- **Vector Store**: ChromaDB
- **LLM/Embeddings**: Ollama (Llama 3), sentence-transformers (all-MiniLM-L6-v2)
- **AI Orchestration**: LangChain

## 🛠 Prerequisites

- Docker Desktop
- Git
- At least 8GB RAM (16GB recommended for running Ollama)

## ⚡ Quick Start (Docker)

1. **Clone and Configure**
   ```bash
   git clone <repo>
   cd enterprise-knowledge-assistant
   cp .env.example .env
   ```

2. **Start Services**
   ```bash
   docker-compose up --build -d
   ```

3. **Pull Local LLM (Ollama)**
   ```bash
   docker exec -it <project>-ollama-1 ollama pull llama3
   ```
   *Note: This might take a few minutes depending on your internet speed.*

4. **Initialize Database and Seed Demo Data**
   ```bash
   # The entrypoint.sh handles migrations automatically.
   # Seed the knowledge base with sample HR/IT documents:
   docker exec -it <project>-backend-1 python manage.py shell -c "from scripts.seed_data import seed_data; seed_data()"
   ```

5. **Access the App**
   - Open your browser to `http://localhost:5173`
   - Login with the default admin account:
     - Email: `admin@example.com`
     - Password: `admin123`

## 📊 Running Evaluations

Want to prove the RAG system reduces hallucinations compared to the TF-IDF baseline? Run the evaluation suite:

```bash
docker exec -it <project>-backend-1 python scripts/run_evaluation.py
```
This tests 5 standard questions against both pipelines and calculates faithfulness and hallucination scores.

## 🤖 Discord Bot Integration

1. Go to Discord Developer Portal and create an app.
2. Get the Bot Token and paste it in your `.env` file as `DISCORD_BOT_TOKEN`.
3. Enable "Message Content Intent" in the Discord Developer Portal.
4. Run the bot:
   ```bash
   docker exec -d <project>-backend-1 python manage.py run_discord_bot
   ```
5. Invite the bot to your server and mention it: `@KnowledgeBot What is the PTO policy?`

## 📂 Project Structure
- `/backend`: Django API, apps for chat, documents, embeddings, and evaluation.
- `/frontend`: React application with dark theme and glassmorphism UI.
- `/scripts`: Utilities for seeding data and running evaluations.
