import os
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM
from langchain_core.runnables import RunnableSequence

# Configuration from environment variables
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

# Patching for Pydantic/LangChain compatibility
try:
    from langchain_core.caches import BaseCache
    from langchain_core.callbacks import Callbacks
except ImportError:
    class BaseCache: ...
    class Callbacks: ...

OllamaLLM.model_rebuild(force=True)

llm = OllamaLLM(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL, temperature=0)

interpret_prompt = PromptTemplate.from_template("""
You are a strict data reasoning assistant that helps generate SQL queries ONLY for the given database schema.
If the user question is unrelated, respond EXACTLY with: OFF_TOPIC

Database Schema:
{schema}

Question: 
{question}
                                                
Return exactly four bullet points:
1) Intent — what the user wants.
2) SQL Operation — e.g., SELECT, COUNT, etc.
3) Tables and Columns — list exact table/column names.
4) Reasoning — short explanation of how to achieve the result.
""")

interpret_chain = interpret_prompt | llm | StrOutputParser()