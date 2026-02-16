import os
import sys
import re
import json
import asyncio
from typing import Any, Type

import psycopg
from pydantic import BaseModel, Field
from langchain_core.tools import BaseTool

# MCP SDK
from mcp.server.fastmcp import FastMCP
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Environment variable for the Database String
# Format: postgresql://user:password@hostname:port/dbname
PG_DSN = os.getenv("PG_DSN", "postgresql://user:password@localhost:5432/sample_db")

# =========================================================
# 🛡️ MCP SERVER: Database Interface
# =========================================================

def make_mcp_app() -> FastMCP:
    """Creates a FastMCP server instance to interface with Postgres."""
    app = FastMCP("generic-sql-service")

    @app.tool()
    def query_database(sql: str, limit: int = 1000):
        """
        Executes a read-only SQL SELECT query.
        """
        sql_clean = sql.strip().strip(";")
        
        # Security Guardrail: Only SELECT allowed
        if not sql_clean.lower().startswith("select"):
            raise ValueError("Unauthorized: Only SELECT queries are permitted.")

        # Enforcement of LIMIT
        if limit and not re.search(r"\blimit\b\s+\d+", sql_clean, flags=re.IGNORECASE):
            sql_clean = f"{sql_clean} LIMIT {int(limit)}"

        with psycopg.connect(PG_DSN) as conn:
            with conn.cursor() as cur:
                cur.execute(sql_clean)
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, r)) for r in cur.fetchall()]

    return app

def run_server():
    app = make_mcp_app()
    app.run()

# =========================================================
# ⚙️ SQL SANITIZER (Logic Layer)
# =========================================================

def _sanitize_sql(sql: str) -> str:
    """
    Prevents NULL propagation by wrapping numeric columns in COALESCE.
    """
    replacements = {
        r"SUM\s*\(\s*([^)]+?)\s*\)": r"SUM(COALESCE(\1, 0))",
        r"AVG\s*\(\s*([^)]+?)\s*\)": r"AVG(COALESCE(\1, 0))",
    }
    for pattern, repl in replacements.items():
        sql = re.sub(pattern, repl, sql, flags=re.IGNORECASE)
    return sql

# =========================================================
# 🧰 LANGCHAIN TOOL WRAPPER
# =========================================================

class SQLInput(BaseModel):
    sql: str = Field(..., description="A read-only SQL SELECT statement.")

class MCPPostgresTool(BaseTool):
    """Bridge between LangChain Agents and the MCP Server."""

    name: str = "database_query_tool"
    description: str = "Executes SQL SELECT queries via MCP and returns JSON results."
    args_schema: Type[BaseModel] = SQLInput

    def _run(self, sql: str) -> str:
        return asyncio.run(self._execute_query(sql))

    async def _arun(self, sql: str) -> str:
        result = await self._execute_query(sql)
        return json.dumps(result, indent=2, ensure_ascii=False)

    async def _execute_query(self, sql: str) -> Any:
        sql = _sanitize_sql(sql)
        
        # Orchestrate the MCP lifecycle
        server_params = StdioServerParameters(
            command=sys.executable,
            args=[os.path.abspath(__file__), "--server"],
            env=os.environ.copy(),
        )

        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                mcp_res = await session.call_tool("query_database", {"sql": sql})
                return self._parse_mcp_output(mcp_res)

    def _parse_mcp_output(self, mcp_res: Any):
        # Generic parsing logic to extract rows from MCP response object
        if hasattr(mcp_res, "content"):
            for item in mcp_res.content:
                if hasattr(item, "text"):
                    return json.loads(item.text)
        return []

if __name__ == "__main__":
    if "--server" in sys.argv:
        run_server()