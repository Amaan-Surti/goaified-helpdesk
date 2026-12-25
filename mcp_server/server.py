"""The only door to employee data: five small tools, each with one fixed SQL query.

- The model picks a tool and fills in simple values. It never writes SQL.
- Who is asking comes from a signed header (identity.py), never from the model.
- Postgres decides which rows that person may see (row-level security in db/01_schema.sql).
  So even a mistake in this file would not show one employee another one's leave.
"""

import os
import re
from contextlib import contextmanager
from typing import Literal

import psycopg
from mcp.server.fastmcp import Context, FastMCP
from psycopg.rows import dict_row

from mcp_server import identity

NOT_ALLOWED = ("Not allowed. The signed-in person can only see their own records. "
               "Managers can also see their team, and HR can see everyone.")
NOT_SIGNED_IN = "Not allowed. Nobody is signed in."

mcp = FastMCP("employee-records", host="0.0.0.0", port=9000, stateless_http=True)


@contextmanager
def database(me: str):
    """One transaction as the signed-in employee. The setting ends with the transaction."""
    with psycopg.connect(os.environ["MCP_DATABASE_URL"], row_factory=dict_row, connect_timeout=5) as conn:
        conn.execute("SELECT set_config('app.employee_id', %s, true)", (me,))
        yield conn


def who_is_asking(ctx: Context) -> str | None:
    return identity.read(ctx.request_context.request.headers.get(identity.HEADER))


def clean_id(employee_id: str | None, me: str) -> str:
    """'' means the signed-in person. 'e-102' and 'E 102' are read as E102."""
    text = re.sub(r"[\s-]", "", employee_id or "").upper()
    return text or me


def read_records(ctx: Context, employee_id: str | None, query: str) -> dict:
    """Shared by the two tools that read one person's records."""
    me = who_is_asking(ctx)
    if not me:
        return {"error": NOT_SIGNED_IN}
    target = clean_id(employee_id, me)
    with database(me) as conn:
        if not conn.execute("SELECT can_see(%s) AS ok", (target,)).fetchone()["ok"]:
            return {"error": NOT_ALLOWED}
        person = conn.execute("SELECT id, name FROM employees WHERE id = %s", (target,)).fetchone()
        if not person:
            return {"error": f"There is no employee with ID {target}."}
        return {"employee": person, "records": conn.execute(query, (target,)).fetchall()}


@mcp.tool()
def get_leave_balance(ctx: Context, employee_id: str = "") -> dict:
    """Days of annual, sick and casual leave: entitled, used and left this year.
    Leave employee_id empty for the signed-in person. Give an ID like E102 only when asked about someone else."""
    return read_records(ctx, employee_id, """
        SELECT leave_type, entitled::float, used::float, (entitled - used)::float AS days_left
        FROM leave_balances WHERE employee_id = %s ORDER BY leave_type""")


@mcp.tool()
def get_devices(ctx: Context, employee_id: str = "") -> dict:
    """Laptops and other equipment given to an employee, with age, issue date and warranty.
    Leave employee_id empty for the signed-in person. Give an ID like E102 only when asked about someone else."""
    return read_records(ctx, employee_id, """
        SELECT asset_tag, kind, model, issued_on::text, warranty_until::text,
               warranty_until >= current_date AS in_warranty,
               round((current_date - issued_on) / 365.25, 1)::float AS age_in_years
        FROM devices WHERE employee_id = %s ORDER BY issued_on""")


@mcp.tool()
def find_colleague(ctx: Context, name_or_id: str) -> dict:
    """Company directory: find people by name or employee ID. Gives ID, job, department, manager and joining date.
    Use it to turn a name into an employee ID, or to answer "who is my manager"."""
    if not who_is_asking(ctx):
        return {"error": NOT_SIGNED_IN}
    text = name_or_id.strip()
    with database("") as conn:
        found = conn.execute("""
            SELECT e.id, e.name, e.job_title, e.department, m.name AS manager, e.joined_on::text
            FROM employees e LEFT JOIN employees m ON m.id = e.manager_id
            WHERE e.id = %s OR strpos(lower(e.name), lower(%s)) > 0
            ORDER BY e.id LIMIT 5""", (clean_id(text, ""), text or "?")).fetchall()
    return {"people": found} if found else {"error": "Nobody with that name or ID."}


@mcp.tool()
def get_my_tickets(ctx: Context) -> dict:
    """The signed-in person's own HR and IT tickets, newest first."""
    me = who_is_asking(ctx)
    if not me:
        return {"error": NOT_SIGNED_IN}
    with database(me) as conn:
        return {"tickets": conn.execute("""
            SELECT 'T-' || id AS ticket, category, title, priority, status, created_at::date::text AS created_on
            FROM tickets ORDER BY id DESC LIMIT 10""").fetchall()}


@mcp.tool()
def create_ticket(ctx: Context, category: Literal["IT", "HR"], title: str, description: str,
                  priority: Literal["normal", "urgent"] = "normal") -> dict:
    """Raise a ticket for the signed-in person. Use it only when they ask for one or say yes to one."""
    me = who_is_asking(ctx)
    if not me:
        return {"error": NOT_SIGNED_IN}
    title, description = title.strip()[:120], description.strip()[:2000]
    if not title or not description:
        return {"error": "A ticket needs a title and a description."}
    with database(me) as conn:
        row = conn.execute("""
            INSERT INTO tickets (employee_id, category, title, description, priority)
            VALUES (%s, %s, %s, %s, %s) RETURNING id, status""",
            (me, category, title, description, priority)).fetchone()
    return {"ticket": f"T-{row['id']}", "status": row["status"], "category": category,
            "title": title, "priority": priority}


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
