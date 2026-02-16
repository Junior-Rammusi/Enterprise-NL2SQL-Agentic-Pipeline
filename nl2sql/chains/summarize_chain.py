import os
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_ollama import OllamaLLM
from langchain_core.runnables import RunnableSequence

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "llama3")

llm = OllamaLLM(model=OLLAMA_MODEL, base_url=OLLAMA_BASE_URL)

summarize_prompt = PromptTemplate.from_template("""
You are a formal assistant that summarizes SQL results for business stakeholders.

Context:
- **User Question:** {question}
- **SQL Executed:** {sql}
- **Query Result (JSON):** {rows}
                                                
Guidelines:
1. Begin with a direct, factual answer.
2. Present lists as bullet points (•). 
3. Format: "• Category: [Name] — Value: [Amount] [Currency]"
4. Keep numbers human-friendly (e.g., "1.2 million").
5. Do not use Markdown tables or technical jargon.
6. Never mention "SQL" or "the database" in your summary.

Tone Example:
"The highest sales by category are as follows:
 • Electronics — 1.5 million ZAR
 • Logistics — 800,000 ZAR
 
Overall, Electronics remains the leading revenue driver."

If result is empty, respond with: "No matching records were found."
""")

summarize_chain = summarize_prompt | llm | StrOutputParser()