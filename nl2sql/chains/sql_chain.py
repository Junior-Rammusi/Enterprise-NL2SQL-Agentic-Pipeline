from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM
import os

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

llm = OllamaLLM(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)

sql_prompt = PromptTemplate.from_template("""
You are a strict SQL generator. Produce valid PostgreSQL SELECT statements based on the provided reasoning and schema.
Return ONLY the SQL. No explanations, no markdown code fences.

Database schema:
{schema}

User Question:
{question}

Reasoning:
{reasoning}

RULES:
- Use ILIKE for string filters.
- Use proper JOINs based on schema relationships.
- Add LIMIT 100 if a limit is not specified.

SQL:
""")

sql_chain = sql_prompt | llm | StrOutputParser()