# HR and IT helpdesk agent

An employee types or speaks a question. The agent answers from company policies with sources, looks up that person's own
leave and equipment, and raises tickets. The same guardrails run on typed and spoken questions.

Tidewell Software is made up. So are its policies, its employees and every number in the database.

![A question answered from policy and employee data, with each step on the right](docs/screenshot.png)

## Run it

You need Docker, and one of these for the language model:

- an [OpenRouter](https://openrouter.ai/settings/keys) key with a small credit limit, or
- [Ollama](https://ollama.com) on this computer with `ollama pull qwen3.5:9b` (free, needs about 8 GB of graphics memory).

```bash
cp .env.example .env        # then edit .env: choose option 1 or 2
docker compose up --build
```

Open http://localhost:8030, pick a person at the top right, and ask. The first build downloads about 1 GB of packages and
speech models. After that it starts in a few seconds.

## How it works

```mermaid
flowchart LR
    typed[Typed question] --> guard
    spoken[Spoken question] --> whisper[Whisper: speech to text] --> guard
    guard{Question check} -- injection or off topic --> refuse[Fixed refusal]
    guard -- ok --> think[Agent: LangGraph + LLM]
    think <--> rag[(Policies in pgvector)]
    think <-- signed employee note --> mcp[MCP server: 5 tools]
    mcp <-- row-level security --> pg[(Employee data in Postgres)]
    think --> check{Answer check}
    check -- problem, once --> think
    check -- ok --> out[Answer with sources] --> piper[Piper: text to speech]
```

| File | What it does |
|---|---|
| `app/agent.py` | The LangGraph graph: check the question, think, use tools, check the answer |
| `app/guardrails.py` | Injection patterns, topic check, hiding personal details, answer check |
| `app/rag.py` | Loads the policies into pgvector and searches them |
| `app/speech.py` | Whisper and Piper, both inside the container |
| `app/main.py` | Web server and sign-in |
| `mcp_server/server.py` | The five MCP tools. The only code that touches employee data |
| `mcp_server/identity.py` | The signed note that tells the MCP server who is asking |
| `db/` | Tables, access rules, made-up data |

## Guardrails

**The model never decides who is asking.** The app signs the employee ID after sign-in and sends it to the MCP server in a
request header. The model cannot see or write that header. The MCP server passes the ID to Postgres, and row-level security
decides which rows come back: your own, your team's if you are a manager, everyone's if you are HR. If the model is fooled,
it still only gets what the signed-in person may see.

**The tools are narrow.** Each one runs one fixed query with parameters. The model never writes SQL. Four tools only read.
The fifth adds a ticket for the signed-in person. The MCP login cannot read the table with phone numbers, PAN, bank accounts and
salaries at all, and the agent's own login can read nothing but policy text.

**Before the agent sees a question**, fixed patterns catch the common injection attempts, after undoing invisible and look-alike
characters. Then a small model call sorts it: fine, off topic, or injection. Anything other than a clear "OK" is refused.

**Before the person sees an answer**, code checks that every figure appears in what the tools returned and that every source is
one the search really found. A bad answer goes back once. If the second one is bad too, the person is told so.

**Personal details** (email, phone, PAN, Aadhaar, card and account numbers) are hidden in the question before it goes to the
model, and in the answer.

**Voice has no side door.** The recording goes to the server, Whisper turns it into text, and that text goes into the same
function as a typed question.

## The 10 test questions

These are the real answers, written here by `scripts/run_questions.py`. The spoken ones were asked with recordings in
`tests/audio`, made with a computer voice.

<!-- answers start -->
<!-- answers end -->

Run them again with `python scripts/run_questions.py` while the helpdesk is running.

## Tests

```bash
docker compose run --rm --build tests
```

These use a scripted model, so they need no key and give the same result every time. The policy search, MCP server, database
and speech models are the real ones.

## Limits

LIMITS

## What I would improve

IMPROVE
