# Agentic NL2SQL Intelligence Pipeline

A high-performance, deterministic AI pipeline that translates Natural Language queries into validated SQL execution. This system utilizes **LangChain Expression Language (LCEL)** and **Agentic Orchestration** to provide a secure bridge between LLMs and Relational Databases (PostgreSQL).

## 🌟 Key Features
- **Intent Interpretation Layer:** Prevents SQL injection and "off-topic" hallucinations by validating user intent before query generation.
- **MCP Integration Ready:** Designed to work with the **Model Context Protocol (MCP)** for secure, decoupled database interactions.
- **Multistage Reasoning:** Uses a sequence of specialized chains: `Interpret` → `Translate` → `Execute` → `Summarize`.
- **Asynchronous Execution:** Built on **FastAPI** for high-concurrency enterprise environments.

## 🏗️ Architecture
The pipeline follows a strict **Directed Acyclic Graph (DAG)** flow:
1. **Context Ingestion:** Schema metadata is injected into the prompt context.
2. **Intent Analysis:** The LLM determines if the query is answerable by the database.
3. **SQL Generation:** Syntactically correct SQL is generated based on dialect-specific rules.
4. **Tool Execution:** The query is executed via a secure database connector.
5. **Human-Readable Synthesis:** Raw result sets are transformed into natural language insights.

## 🛠️ Tech Stack
- **Framework:** LangChain (Python)
- **API:** FastAPI
- **LLM Support:** Ollama (Local)
- **Database:** PostgreSQL 

## 🚦 Setup
1. Clone the repo
2. Create a `.env` file with your connection strings.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
