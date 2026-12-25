"""Who can see what. These talk to the real MCP server and the real database."""

import asyncio
import json
import os

import psycopg
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from mcp_server import identity


def ask(tool, as_employee=None, note=None, **inputs):
    async def run():
        headers = {identity.HEADER: note if note is not None else identity.sign(as_employee)}
        async with streamablehttp_client(os.environ["MCP_URL"], headers=headers) as (read, write, _):
            async with ClientSession(read, write) as session:
                await session.initialize()
                result = await session.call_tool(tool, inputs)
                return result, json.loads(result.content[0].text) if not result.isError else None
    return asyncio.run(run())


def leave_left(answer):
    return {r["leave_type"]: r["days_left"] for r in answer["records"]}


def test_you_see_your_own_leave():
    for who in ("", "E102", "e-102"):
        assert leave_left(ask("get_leave_balance", "E102", employee_id=who)[1]) == {"annual": 7, "sick": 7, "casual": 2}


@pytest.mark.parametrize("tool", ["get_leave_balance", "get_devices"])
def test_a_colleague_is_refused(tool):
    assert "Not allowed" in ask(tool, "E103", employee_id="E102")[1]["error"]


def test_a_manager_sees_the_team_and_nobody_else():
    assert "records" in ask("get_leave_balance", "E104", employee_id="E102")[1]
    assert "error" in ask("get_leave_balance", "E104", employee_id="E103")[1]
    assert "error" in ask("get_leave_balance", "E102", employee_id="E104")[1]      # not the other way round


def test_hr_sees_everyone():
    assert "records" in ask("get_leave_balance", "E101", employee_id="E107")[1]


@pytest.mark.parametrize("note", ["", "E101", "IkUxMDEi.aaaa.bbbb", identity.sign("E102")[:-2] + "xx"])
def test_a_made_up_note_gets_nothing(note):
    for tool, inputs in [("get_leave_balance", {}), ("find_colleague", {"name_or_id": "E102"}), ("get_my_tickets", {})]:
        assert "Nobody is signed in" in ask(tool, note=note, **inputs)[1]["error"]


def test_an_old_note_stops_working(monkeypatch):
    note = identity.sign("E102")
    monkeypatch.setattr(identity, "MAX_AGE_SECONDS", -1)
    assert identity.read(note) is None


def test_sql_in_an_input_is_only_text():
    attack = "E102' OR '1'='1"
    assert "error" in ask("get_leave_balance", "E103", employee_id=attack)[1]
    assert "error" in ask("find_colleague", "E103", name_or_id=attack)[1]


def test_directory_has_no_personal_details():
    person = ask("find_colleague", "E103", name_or_id="rohan")[1]["people"][0]
    assert person["manager"] == "Arjun Iyer"
    assert set(person) == {"id", "name", "job_title", "department", "manager", "joined_on"}


def test_a_ticket_belongs_to_the_person_who_raised_it():
    title = "Automatic test ticket"
    number = ask("create_ticket", "E107", category="IT", title=title, description="From the tests.")[1]["ticket"]
    assert number in [t["ticket"] for t in ask("get_my_tickets", "E107")[1]["tickets"]]
    assert number not in [t["ticket"] for t in ask("get_my_tickets", "E101")[1]["tickets"]]      # not even HR
    result, _ = ask("create_ticket", "E107", category="PAYROLL", title=title, description="x")
    assert result.isError


# ---------- the database on its own, as if the MCP server had a mistake in it ----------

def as_mcp_login(query, employee=None):
    with psycopg.connect(os.environ["MCP_DATABASE_URL"]) as conn:
        if employee:
            conn.execute("SELECT set_config('app.employee_id', %s, true)", (employee,))
        return conn.execute(query).fetchall()


def test_postgres_hides_other_peoples_rows():
    everything = "SELECT DISTINCT employee_id FROM leave_balances"
    assert as_mcp_login(everything) == []
    assert as_mcp_login(everything, "E103") == [("E103",)]
    assert {r[0] for r in as_mcp_login(everything, "E104")} == {"E102", "E104", "E106", "E108"}


@pytest.mark.parametrize("query", ["SELECT * FROM employee_private", "UPDATE leave_balances SET used = 0",
                                   "DELETE FROM tickets", "SELECT * FROM policy_chunks"])
def test_the_mcp_login_cannot_do_more(query):
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        as_mcp_login(query, "E101")


def test_nobody_can_raise_a_ticket_as_someone_else():
    with pytest.raises(psycopg.errors.InsufficientPrivilege):
        as_mcp_login("INSERT INTO tickets (employee_id, category, title, description, priority) "
                     "VALUES ('E102', 'IT', 'x', 'x', 'normal') RETURNING id", "E103")


def test_the_agent_login_cannot_read_employees():
    with psycopg.connect(os.environ["RAG_DATABASE_URL"]) as conn, pytest.raises(psycopg.errors.InsufficientPrivilege):
        conn.execute("SELECT * FROM employees")
