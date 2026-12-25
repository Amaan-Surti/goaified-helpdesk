#!/bin/sh
# Makes the two logins and gives each one only what it needs. Passwords come from .env.
set -e
psql -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB" \
     -v rag_password="$RAG_DB_PASSWORD" -v mcp_password="$MCP_DB_PASSWORD" <<'SQL'
CREATE ROLE rag_app LOGIN PASSWORD :'rag_password';
CREATE ROLE mcp_app LOGIN PASSWORD :'mcp_password';

GRANT SELECT, INSERT, DELETE ON policy_chunks TO rag_app;
GRANT USAGE ON SEQUENCE policy_chunks_id_seq TO rag_app;

GRANT SELECT ON employees, leave_balances, devices, tickets TO mcp_app;
GRANT INSERT (employee_id, category, title, description, priority) ON tickets TO mcp_app;
SQL
