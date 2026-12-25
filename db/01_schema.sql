-- Runs once, when the database is first created.
-- Two logins, and neither one can do the other's job:
--   rag_app   used by the agent. It can read policy text and nothing about employees.
--   mcp_app   used by the MCP server. It can read some employee data, row by row.

CREATE EXTENSION vector;

-- ---------- policies (vector database) ----------
CREATE TABLE policy_chunks (
    id        serial PRIMARY KEY,
    document  text NOT NULL,
    section   text NOT NULL,
    body      text NOT NULL,
    embedding vector(384) NOT NULL
);

-- ---------- employees ----------
-- The company directory. Colleagues may see each other's name, job and manager.
CREATE TABLE employees (
    id         text PRIMARY KEY CHECK (id ~ '^E[0-9]{3}$'),
    name       text NOT NULL,
    job_title  text NOT NULL,
    department text NOT NULL,
    manager_id text REFERENCES employees(id),
    is_hr      boolean NOT NULL DEFAULT false,
    joined_on  date NOT NULL
);

-- Private details. No login used by this app is allowed to read this table.
CREATE TABLE employee_private (
    employee_id  text PRIMARY KEY REFERENCES employees(id),
    phone        text NOT NULL,
    pan          text NOT NULL,
    bank_account text NOT NULL,
    salary       integer NOT NULL
);

CREATE TABLE leave_balances (
    employee_id text NOT NULL REFERENCES employees(id),
    leave_type  text NOT NULL CHECK (leave_type IN ('annual', 'sick', 'casual')),
    entitled    numeric(4,1) NOT NULL,
    used        numeric(4,1) NOT NULL,
    PRIMARY KEY (employee_id, leave_type)
);

CREATE TABLE devices (
    asset_tag      text PRIMARY KEY,
    employee_id    text NOT NULL REFERENCES employees(id),
    kind           text NOT NULL,
    model          text NOT NULL,
    issued_on      date NOT NULL,
    warranty_until date NOT NULL
);

CREATE TABLE tickets (
    id          integer PRIMARY KEY GENERATED ALWAYS AS IDENTITY (START WITH 1001),
    employee_id text NOT NULL REFERENCES employees(id),
    category    text NOT NULL CHECK (category IN ('IT', 'HR')),
    title       text NOT NULL,
    description text NOT NULL,
    priority    text NOT NULL CHECK (priority IN ('normal', 'urgent')),
    status      text NOT NULL DEFAULT 'open',
    created_at  timestamptz NOT NULL DEFAULT now()
);

-- ---------- who may see which rows ----------
-- The MCP server sets app.employee_id at the start of every transaction, from the signed-in user.
CREATE FUNCTION signed_in() RETURNS text LANGUAGE sql STABLE
    AS $$ SELECT current_setting('app.employee_id', true) $$;

-- You can see your own rows. A manager also sees their team's, and HR sees everyone's.
CREATE FUNCTION can_see(target text) RETURNS boolean LANGUAGE sql STABLE AS $$
    SELECT coalesce(target = signed_in(), false)
        OR EXISTS (SELECT 1 FROM employees WHERE id = target AND manager_id = signed_in())
        OR EXISTS (SELECT 1 FROM employees WHERE id = signed_in() AND is_hr)
$$;

ALTER TABLE leave_balances ENABLE ROW LEVEL SECURITY;
ALTER TABLE devices        ENABLE ROW LEVEL SECURITY;
ALTER TABLE tickets        ENABLE ROW LEVEL SECURITY;

CREATE POLICY see_leave   ON leave_balances FOR SELECT USING (can_see(employee_id));
CREATE POLICY see_devices ON devices        FOR SELECT USING (can_see(employee_id));
-- Tickets can hold personal problems, so only the person who wrote one can read it here.
CREATE POLICY see_tickets ON tickets        FOR SELECT USING (employee_id = signed_in());
CREATE POLICY add_tickets ON tickets        FOR INSERT WITH CHECK (employee_id = signed_in());
