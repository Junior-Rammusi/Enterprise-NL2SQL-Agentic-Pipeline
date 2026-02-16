#!/usr/bin/env python3
import argparse
import asyncio
import json
import os

from fastapi import FastAPI,APIRouter, HTTPException
from pydantic import BaseModel
from langchain.schema.runnable import RunnableSequence, RunnableLambda
from langchain_core.output_parsers import StrOutputParser

# Use environment variables for all sensitive configuration
DB_TYPE = os.getenv("DB_TYPE", "PostgreSQL")
DB_SCOPE_DESCRIPTION = os.getenv("DB_SCOPE_DESCRIPTION", "the provided database")

# These imports remain, but we must sanitize the files they point to
from nl2sql.chains.interpret_chain import interpret_chain
from nl2sql.chains.sql_chain import sql_chain
from nl2sql.chains.summarize_chain import summarize_chain
from nl2sql.db_tool import MCPPostgresTool
from nl2sql.utils import extract_sql, safe_json_dumps, get_schema_hint

app = FastAPI(
    title="Agentic NL2SQL Pipeline",
    description="A secure, decoupled natural language to SQL engine using MCP.",
    version="1.0.0"
)

# Initialize tool - ensure MCP config is loaded via ENV or local config (not hardcoded)
db_tool = MCPPostgresTool()

# =========================================================
# 🧩 Unified LangChain Pipeline
# =========================================================

async def execute_sql_async(inputs):
    sql = inputs.get("sql")
    if not sql:
        return {"question": inputs.get("question"), "sql": None, "rows": []}
    
    # Execute via the decoupled MCP tool
    rows_json = await db_tool._arun(sql)
    rows = json.loads(rows_json)
    return {"question": inputs["question"], "sql": sql, "rows": rows}

execute_sql_runnable = RunnableLambda(execute_sql_async)

def is_off_topic(response_text) -> bool:
    if not isinstance(response_text, str):
        return True
    return "off_topic" in response_text.lower()

main_chain = (
    # Step 1: Interpretation
    RunnableLambda(lambda x: {
        "question": x["question"],
        "schema": get_schema_hint() # Ensure this returns a generic 'Mock Schema' in production
    })
    | RunnableLambda(lambda inputs: interpret_chain.invoke(inputs))
    | RunnableLambda(lambda reasoning_text: {
        "question": "unknown", 
        "reasoning": reasoning_text,
        "schema": get_schema_hint()
    })
    # Step 2: SQL Generation
    | RunnableLambda(lambda payload: (
        {"question": payload["question"], "sql": None}
        if is_off_topic(payload["reasoning"])
        else sql_chain.invoke({
            "question": payload["question"],
            "reasoning": payload["reasoning"],
            "schema": payload["schema"]
        })
    ))
    | RunnableLambda(lambda sql_text: {
        "question": "unknown",
        "sql": extract_sql(sql_text if isinstance(sql_text, str) 
                           else json.dumps(sql_text))
        if isinstance(sql_text, str)
           and "invalid_sql" not in sql_text.lower()
        else None
    })
    # Step 3: Execute SQL
    | execute_sql_runnable
    # Step 4: Summarization
    | RunnableLambda(lambda data: (
        f"I am sorry, but I can only assist with queries related to {DB_SCOPE_DESCRIPTION}."
        if not data.get("sql")
        else summarize_chain.invoke({
            "question": data["question"],
            "sql": data["sql"],
            "rows": safe_json_dumps(data["rows"])
        })
    ))
    | StrOutputParser()
)

# =========================================================
# 🌐 FastAPI Router
# =========================================================

class ChatRequest(BaseModel):
    question: str

router = APIRouter(
    prefix="/chatbot",
    tags=["chatbot"],
)

@router.post("/ask")
async def ask_chatbot(payload: ChatRequest):
    question = (payload.question or "").strip()
    if not question:
        raise HTTPException(status_code=400, detail="Missing 'question'")

    try:
        result = await main_chain.ainvoke({"question": question})
        # Basic formatting for clean output
        result = result.replace("**", "").replace("|", "•").strip()
        return {"answer": result}
    except Exception as e:
        # Avoid leaking internal DB error strings to the user
        raise HTTPException(status_code=500, detail="Internal processing error")

@router.get("/health")
def health_check():
    return {
        "status": "active",
        "service": "Generic NL2SQL Orchestrator",
        "stack": {
            "llm": "Ollama (Local)",
            "database": f"{DB_TYPE} via MCP",
        },
    }



# Include the router in the app
app.include_router(router)

@app.get("/")
async def root():
    return {"message": "Welcome to the NL2SQL Pipeline API. Use /docs for Swagger UI."}

# =========================================================
# 💻 CLI Support
# =========================================================

def parse_args():
    parser = argparse.ArgumentParser(
        description="CLI tool to test the NL2SQL pipeline"
    )
    parser.add_argument("--ask", type=str, help="Run a single question via CLI")
    return parser.parse_args()

if __name__ == "__main__":
    args = parse_args()
    if args.ask:
        # Run CLI test
        async def run_cli():
            result = await main_chain.ainvoke({"question": args.ask})
            print("\n=== Final Answer ===\n", result)
        asyncio.run(run_cli())