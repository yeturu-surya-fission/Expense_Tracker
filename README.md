# Expense Tracker: chat-based expenses and bill splitting on Telegram

Tell the bot what you spent, in plain words. It keeps your expenses, warns you about budgets, and splits bills with
friends and trip groups, Splitwise style, all inside Telegram.

There are **no bank or cash accounts**: "spent 300 on ice cream" simply adds ₹300 to your expenses.

## See it working

**Personal chat**

![Personal chat 1](assets/img/personal-chat-1.png) ![Personal chat 2](assets/img/personal-chat-2.png)

**Group chat**

![Group chat](assets/img/group-chat.png)

**Company manager reimbursement scenario**

![Manager reimbursement](assets/img/manager-reimbursement.png)

## What it does

|                            |                                                                                                                                                                                                                                                                                                         |
| -------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🔴 **Expenses**            | "spent 300 on ice cream", "paid 1200 for petrol yesterday". Any phrasing, any language. Undo any entry.                                                                                                                                                                                                 |
| 🎯 **Budgets**             | "set a limit of 3k for food". Alerts at 50%, 80% and 100%, once per month per threshold.                                                                                                                                                                                                                |
| 📊 **Reports**             | Summary by category, any month / day / range, month-by-month trend, day-by-day view, with ◀ ▶ month buttons.                                                                                                                                                                                            |
| 📄 **Statement import**    | Send a bank-statement PDF: spending rows become expenses after you confirm (credits and ATM withdrawals are skipped).                                                                                                                                                                                   |
| 👥 **Friends**             | "add friend Surya 123456789" (nickname + Telegram id), or `/invite` for a link they just tap.                                                                                                                                                                                                           |
| 💸 **Split a bill**        | "dinner 3000, split equally with Surya, Ravi and Anil". Everyone is told what they owe.                                                                                                                                                                                                                 |
| 💳 **Dues**                | `/dues`: one total per person (not one line per bill), with **✅ I paid** / **✅ Received** buttons. What two friends owe each other cancels out automatically. Pay only part: "I paid Surya 300".                                                                                                      |
| 🧾 **Work reimbursements** | `/reimburse`: work expenses kept **apart** from your spending, "will I get a refund on this room?" answered from your company's real policy, claims checked by the company's **Finance Agent** (over A2A) and approved by your manager in Telegram. See [docs/REIMBURSEMENT.md](docs/REIMBURSEMENT.md). |
| 🧳 **Group chats**         | Add the bot to a Telegram group: it sets itself up. Anyone mentions it to add expenses, then "split the bill" posts who owes what and DMs each person their bill.                                                                                                                                       |

### Splitting a bill

1. You say: _"went to dining, paid 3k, split equally with Surya, Ravi, Anil"_ (you are included: ₹750 each).
2. If you didn't say how to split, the bot **asks** with buttons: _Equally_ / _I'll tell the amounts_.
   With 4+ people it first asks: _one-off split_ or _create a group_.
3. **Your** ₹750 is saved as your expense. Each friend gets a private message: _"Kiran paid for dining. Your share: ₹750. [✅ I paid]"_
4. A friend taps **I paid**: the message disappears and their ₹750 is logged in **their** expenses.
   The person owed gets _"Surya says he paid ₹750. [✅ Received] [✖ Not yet]"_.
   **Received** settles it; **Not yet** puts it back on his list and removes the expense again.
5. Unpaid shares are re-sent every 48 hours (`REMINDER_EVERY_HOURS`). `/dues` shows who owes whom.

**Splitting something you just logged.** "I paid 500 for petrol", then "split it with Surya": the plain ₹500 expense is replaced by the
split (your ₹250 share), so the petrol is not counted twice. This only happens for the same amount, logged within the last hour.

### Dues, paying and netting

- **One total per person.** `/dues` shows _"You owe Surya ₹350"_, not a line per tea or pizza. Under it: **✅ I paid Surya ₹350**.
  For money owed to you that was marked paid: **✅ Received from Surya ₹350** and **✖ Not yet**. The message edits in place.
- **Opposite debts cancel.** If Surya owes you ₹50 and you owe him ₹50, both are settled automatically and both of you get a
  _"🔁 netted off"_ message. Both people's own shares stay in their expenses. Netting runs when a new split is made and again whenever
  `/dues` is opened. Debts already marked "paid" are in flight and left alone.
- **Pay part of it.** _"I paid Surya 300"_ takes exactly ₹300 off, oldest bill first (a bigger bill is cut in two). The rest stays due,
  and Surya is asked to confirm **Received** or **Not yet**. _"Not yet"_ puts back only that part. No amount (_"paid Ravi back"_) means everything.
- A netted split can no longer be cancelled with the **Cancel split** button.

## Commands

Type `/` in Telegram to see them. There is no permanent keyboard under the text box.

| Private chat                                    |                                                                    |
| ----------------------------------------------- | ------------------------------------------------------------------ |
| `/summary`                                      | Spending summary with ◀ ▶ month buttons                            |
| `/history`                                      | Recent expenses (`/recent` works too)                              |
| `/budgets`                                      | Budget progress                                                    |
| `/daily` · `/trend`                             | Day-by-day and month-by-month spending                             |
| `/friends` · `/invite`                          | Your friends; your invite link                                     |
| `/dues`                                         | Who owes whom, with the pay buttons                                |
| `/reimburse`                                    | Work reimbursements: add, send a claim, see claims, ask the policy |
| `/join CODE` · `/claims` · `/policy <question>` | Join your company · your claims · ask the company policy           |
| `/undo` · `/help`                               | Undo the last expense; what you can say                            |

| Group chat |                                                    |
| ---------- | -------------------------------------------------- |
| `/settle`  | Settle up the group (asks first)                   |
| `/people`  | Who the bot knows in this group                    |
| `/summary` | Who paid what and who is owed (`/group` works too) |
| `/help`    | How to use the bot here                            |

### Several bills, different payers (a party night)

_"I paid 2500 for food, Surya paid 600 for ice cream and Komal paid 3500 for the bar. Who pays whom?"_
The bot takes all the bills **at once**, shares the ₹6,600 equally (₹2,200 each) and nets everyone's paid-vs-share, so you get the
**fewest payments** instead of one per bill. The reply first says **who pays whom**, then shows each person's maths
(_owes = share − paid_) with the bills behind it, so anyone can check it:

```
💸 Who pays whom
• surya → Komal Kumar  ₹1,300
• surya → You  ₹300

📋 Each person  (owes = share − paid)
• surya owes ₹1,600
   (share ₹2,200: party food ₹833.33, ice cream ₹200, bar ₹1,166.67 · paid ₹600: ice cream ₹600)
• Komal Kumar gets back ₹1,300
   (share ₹2,200: ... · paid ₹3,500: bar ₹3,500)
• You get back ₹300
   (share ₹2,200: ... · paid ₹2,500: party food ₹2,500)
```

Each person also gets their own bill privately (whom to pay, the same items, and an **I paid** button); people owed money are told what
they'll receive, and your own ₹2,200 is saved to your expenses. A person who owes two people records their share once, on their first
payment. The odd paise are spread across bills so amounts stay clean. Group settle-up (`/settle`) uses the same format.

### Group chats (trips, flatmates, any outing)

1. **You create a Telegram group, add your friends, and add the bot.** That's the whole setup: the bot makes the expense group
   by itself (named after the chat) and posts a short welcome. There is no `/creategroup`, no `/join`, no button to press.
2. **Anyone in the group can use it, friends of yours or not**, by **mentioning the bot**:
   - `@bot I paid 1000 for petrol`
   - `@bot Surya paid 600 for ice cream`
   - `@bot paid 900 for the cab, split between me and Surya`
   - the whole outing at once: `@bot I paid 2500 for food, Surya 600 for ice cream, Komal 3500 for the bar, split it`
     If the split isn't stated the bot **asks**: _Equally_ / _Always equally in this group_ / _I'll tell the amounts_.
3. `@bot split the bill` (or `/settle`) asks for confirmation, then posts in the group **who pays whom** and **each person's maths with
   the bills behind it**, as above. Each person also gets their own bill privately, with the same items and an **I paid** button.
   People who owe nothing are told what they're owed; shares are saved to everyone's own expenses.
4. Debtors tap **I paid**, the person owed taps **Received** (or **Not yet**), exactly as in a one-off split.

**Who counts as a member.** A bot cannot list a group's members, so it learns them from: the person who added it, "X joined" notices
(people who leave are left out of future splits), your friends who are in the chat (checked once when it's added; this is only
guaranteed if the bot is a group admin), and **anyone who mentions it**. Before a split it compares its list with Telegram's member count
and says _"I only know 3 of the 5 people, the others should mention me once"_ so nobody is left out silently.

**Access.** Everyone in a group the owner added the bot to can use it, in the group and in their private chat with it. If a stranger
adds the bot to some other group, it leaves. Group members cannot add the bot to further groups.

> **Telegram limits to know:**
>
> - A bot can only message people who pressed **Start** on it once. If someone owes money and hasn't, the bot **tags them in the group
>   with a Start button** and their bill arrives the moment they press it.
> - Bots can't create groups or add members: you do that part.
> - In groups the bot only reacts to an **@mention**, a reply to its message, or a `/command`. Keep BotFather's **privacy mode ON**
>   (the default): then Telegram doesn't even deliver ordinary messages, so it can't read your friends' chat.

## Architecture

## System architecture

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Segoe UI, Helvetica, Arial","fontSize":"16px","primaryColor":"#f1f5f9","primaryBorderColor":"#475569","lineColor":"#334155"}}}%%
flowchart LR
    subgraph TG["Telegram"]
        direction TB
        PC["Private chats"]
        GC["Group chats"]
        MB["Manager bot"]
    end
    subgraph BOT["Telegram bot (app/)"]
        direction TB
        BL["Bot layer<br/>handlers, buttons, PDF upload"]
        RU["Runner<br/>pause and resume"]
        AG["LangGraph agent<br/>agent, tools, respond"]
        MC["MCP client<br/>short-lived token + HTTP"]
        BL --> RU --> AG --> MC
    end
    subgraph MCP["MCP server (mcp_server/)"]
        direction TB
        AU["Auth<br/>RS256 JWT, rate limit, audit"]
        TL["Tools<br/>scope + context gate"]
        DM["Domain, no LLM<br/>expenses, budgets, splits, debts"]
        OB["Outbox, reminders,<br/>A2A client"]
        AU --> TL --> DM --> OB
    end
    subgraph FIN["Finance Agent (finance_agent/)"]
        direction TB
        A2["A2A server<br/>agent card, skills"]
        PO["Policy parser + QA"]
        EN["Policy engine<br/>exact decimals"]
        A2 --> PO --> EN
    end
    LLM["CodeVector LLM gateway"]
    D1[("Postgres<br/>agent memory")]
    D2[("Postgres<br/>expense data")]
    D3[("Postgres<br/>policy + claims")]
    PC & GC <--> BL
    MB <--> A2
    MC ==>|"HTTP + Bearer"| AU
    OB ==>|"A2A + signed token"| A2
    A2 -.->|"HMAC webhook"| OB
    AG --> LLM
    PO --> LLM
    AG --> D1
    DM --> D2
    EN --> D3
    classDef bot fill:#f1f5f9,stroke:#475569,color:#0f172a
    classDef mcp fill:#ecfdf5,stroke:#0f766e,color:#0f172a
    classDef fin fill:#fef3c7,stroke:#b45309,color:#0f172a
    class BL,RU,AG,MC bot
    class AU,TL,DM,OB mcp
    class A2,PO,EN fin
```

### Reimbursement claim journey (A2A)

```mermaid
%%{init: {"theme":"base","themeVariables":{"fontFamily":"Segoe UI, Helvetica, Arial","fontSize":"15px","actorBkg":"#e0f2fe","actorBorder":"#0284c7","signalColor":"#334155","noteBkgColor":"#fffbeb","noteBorderColor":"#b45309"}}}%%
sequenceDiagram
    autonumber
    actor E as Employee
    participant T as Expense bot + MCP server
    participant F as Finance Agent
    actor M as Manager
    E->>T: work expense: hotel 15000
    T->>F: A2A check_expense (2-min RS256 token)
    F-->>T: needs nights and receipt
    T-->>E: How many nights? Send the receipt
    E->>T: 2 nights + receipt photo
    E->>T: send my claim
    T->>F: A2A submit_claim + receipts
    Note over F: Policy engine<br/>2 nights x 6,000 = 12,000
    F->>M: claim card: Approve / Reject / Edit / Ask
    M->>F: Approve
    F-->>T: signed webhook (HMAC), retried until accepted
    T-->>E: Claim approved: 12,450
```

Two services that only talk over HTTP. The **MCP server** owns the tools, the logic, the database and the authentication; the **Telegram bot**
owns Telegram and the AI, and can reach expense data **only** through MCP requests carrying a token the server issued.

A **third, separate service, the Finance Agent** (`finance_agent/`), plays a company's finance team for work reimbursements. The MCP server talks to it
over **A2A**; the two share no code and no database (a test enforces it). How it works: [docs/REIMBURSEMENT.md](docs/REIMBURSEMENT.md).

```mermaid
flowchart LR
    U["👤 Telegram<br/>private chat or group"] <--> BOT
    subgraph BOTSVC["Telegram bot (app/)"]
        BOT["Handlers · buttons"] -->|"free text"| AG["LangGraph agent<br/>agent → tools → respond"]
        AG --> LLM["☁️ CodeVector gateway<br/>(OpenAI-compatible)"]
        BOT -->|"buttons, /commands, PDF"| CLI
        AG --> CLI["MCP client<br/>tokens + HTTP"]
        OUT["Outbox deliverer"]
    end
    subgraph MCPSVC["MCP server (mcp_server/)"]
        AUTH["JWT auth"] --> TOOLS["Tools"] --> DOM["Domain<br/>expenses · budgets · splits<br/>groups · debts · reports"]
        DOM --> OBX["Outbox + reminders"]
    end
    CLI ==>|"HTTP + Bearer token on every request"| AUTH
    OUT ==> TOOLS
    OUT --> U
    DOM --> DB1[("Postgres<br/>expense data")]
    AG --> DB2[("Postgres<br/>agent memory")]
```

| Folder                          | Role                                                                                                                                                                                                                                                     |
| ------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `mcp_server/domain/`            | **All the logic, no LLM, no Telegram.** `expenses`, `budgets`, `reports`/`views`, `friends`, `splits` (shares to the paisa), `groups` (settle-up), `debts` (pay / confirm lifecycle), `notices` + `outbox` (every message to other people), `statements` |
| `mcp_server/tools/`             | The MCP tools and the gate every call passes (scope, chat context, rate limit, idempotency, audit). Private and group chats see different tools                                                                                                          |
| `mcp_server/auth/`              | RS256 JWT tokens, JWKS, `/auth/token`, `/auth/session`, `/auth/revoke`                                                                                                                                                                                   |
| `mcp_server/reimbursement/`     | Work expenses and claims, the A2A client to the Finance Agent, and the webhook that receives its decisions                                                                                                                                               |
| `mcp_server/db/`, `migrations/` | SQLAlchemy models and Alembic migrations                                                                                                                                                                                                                 |
| `app/mcp_client/`               | The bot's only way to the data: token manager + MCP calls                                                                                                                                                                                                |
| `app/agent/`                    | LangGraph graph, runner (pause/resume), prompt, tool lists per chat type, LLM factory (CodeVector), statement parser                                                                                                                                     |
| `app/bot/`                      | Telegram: private chat, group chat, payment buttons, statement upload, `/reimburse`, outbox delivery                                                                                                                                                     |
| `finance_agent/`                | **The Finance Agent**, a separate service: company policy, policy Q&A, claim checks, the A2A endpoint, and the manager's own Telegram bot. File-by-file map in [finance_agent/README.md](finance_agent/README.md)                                        |

### How a message flows

`agent` asks the LLM which tools to call → `tools` runs them **one per step**, each as an MCP request made with a token for the person who is
chatting → `respond` builds the reply from the tool output (no second LLM call). The LLM never writes text to the user; anything off-topic gets
a fixed refusal. If something is missing (_how to split?_, _one-off or group?_, _settle now?_) the server answers `input_required` **before
writing anything**; the bot shows buttons, pauses (saved in Postgres, so it survives restarts), and calls the same tool again with the answer.

### Security in one paragraph

Every MCP request is authenticated and authorized: RS256 JWT bound to this server, 10-minute service tokens and 30-minute per-person session
tokens, revocation, scope and chat-context checks, rate limiting and an audit log. Tools take no identity argument (the person comes from
the token), writes carry idempotency keys, and the architecture is enforced by a test (the bot may not import the server, SQLAlchemy or
a database driver).

### Data

`users`, `friends` (nicknames are private to each owner), `expenses` (never deleted, undo = `voided_at`), `budgets`, `budget_alerts`,
`groups`, `group_members` (with `left_at`), `shared_expenses` + `shares` (who owes how much), `debts` (pending → claimed → settled),
`statement_imports`, `company_links`, `work_expenses`, `work_claims`, `policy_chats` (work reimbursements), plus `outbox`, `audit_log`, `revoked_tokens`,
`idempotency`. The bot's own database holds only LangGraph's checkpoints; the Finance Agent has its own database (companies, policy versions, claims).

## Run

1. Telegram: @BotFather → `/newbot` → copy the token (the **whole** token, `123456789:AAE...`). Your id: @userinfobot.
2. `cp .env.example .env` and fill `TELEGRAM_BOT_TOKEN`, `CODEVECTOR_API_KEY`, `ALLOWED_TELEGRAM_IDS`, and `MCP_BOT_CLIENT_SECRET`
   (a long random string both services share: `python -c "import secrets; print(secrets.token_urlsafe(48))"`).
   `CODEVECTOR_MODEL` and `CODEVECTOR_BASE_URL` have working defaults. docker-compose passes these to the bot container, and `compose up`
   stops with a message if `CODEVECTOR_API_KEY` or `MCP_BOT_CLIENT_SECRET` is missing.
   For work reimbursements also set `FINANCE_WEBHOOK_SECRET` (another long random string) and `FINANCE_TELEGRAM_BOT_TOKEN` (a **second** bot for the manager).
   `compose up` stops with a message if `FINANCE_WEBHOOK_SECRET` is missing. Details: [docs/REIMBURSEMENT.md](docs/REIMBURSEMENT.md#setup).
3. **Docker (recommended):** `docker compose up --build` starts six containers: `mcp` (:8001), `bot` (:8000), `finance` (:8002) and a Postgres for each.
   The database is **new** (`expense_mcp`, volume `pgdata_mcp`; the bot's `expense_bot`, volume `pgdata_bot`); the data of the earlier
   versions (volumes `pgdata`, `pgdata_expense`) is untouched.

**Local (no Docker):** Python 3.12, three Postgres databases, `uv sync`, then in three terminals
`python -m mcp_server`, `python run.py` (not plain uvicorn on Windows: see `run.py`) and `python -m finance_agent`. Set `MCP_DATABASE_URL`,
`BOT_DATABASE_URL`, `MCP_SERVER_URL` and `FINANCE_DATABASE_URL` in `.env` (without the Finance Agent running, only the reimbursement actions say "the finance service isn't reachable"; everything else works).

**Production:** `TELEGRAM_MODE=webhook`, `PUBLIC_URL=https://your.domain`, a strong `TELEGRAM_WEBHOOK_SECRET`; for the server
`MCP_ENV=production` with `MCP_JWT_PRIVATE_KEY` (`python -m mcp_server.auth.genkey`). Details: [docs/MCP.md](docs/MCP.md).

`ALLOWED_TELEGRAM_IDS` (enforced by the MCP server) limits who can start using the bot; anyone you add as a friend (or who opens your invite
link) can use it too.

**Tests:** they run the real server in-process and talk to it only through MCP, like the bot does. They need three **scratch** Postgres
databases (the finance tests drop and recreate their tables, so never point them at your real data). The compose databases are the easy way:

1. Start the databases. They are published on the host at `15432` (mcp), `15433` (bot) and `15434` (finance), not `5432`, so they don't clash
   with a Postgres you already run. Change a port with `MCP_DB_PORT`, `BOT_DB_PORT` or `FINANCE_DB_PORT`.
   ```bash
   docker compose up -d mcp-db bot-db finance-db
   ```
2. Create one scratch database in each (once):
   ```bash
   docker compose exec -T mcp-db     psql -U expense -d expense_mcp     -c "CREATE DATABASE expense_mcp_test;"
   docker compose exec -T bot-db     psql -U expense -d expense_bot     -c "CREATE DATABASE expense_bot_test;"
   docker compose exec -T finance-db psql -U expense -d expense_finance -c "CREATE DATABASE expense_finance_test;"
   ```
3. Add these to `.env` (`TEST_BOT_DATABASE_URL` is a psycopg URL, the other two are asyncpg):
   ```
   TEST_MCP_DATABASE_URL=postgresql+asyncpg://expense:expense@localhost:15432/expense_mcp_test
   TEST_BOT_DATABASE_URL=postgresql://expense:expense@localhost:15433/expense_bot_test
   TEST_FINANCE_DATABASE_URL=postgresql+asyncpg://expense:expense@localhost:15434/expense_finance_test
   ```
4. `uv sync`, then `uv run pytest`. `tests/conftest.py` reads only those three keys from `.env`; a real environment variable wins, so CI can set its own.

If you changed `MCP_DB_PASSWORD`, `BOT_DB_PASSWORD` or `FINANCE_DB_PASSWORD`, use that password instead of `expense`. Without these variables the
tests fall back to `localhost:5432`, which is usually a different Postgres, and nearly every test fails with `password authentication failed`.

## Evals: does the agent pick the right tool?

Tests prove the **server** is right. The evals prove the **model** is right: given a real message, does it call the right tool with the right
arguments? `evals/` holds a **104-case golden dataset** that is run against the real `SYSTEM_PROMPT` and the real MCP tool definitions.

**No tool is ever executed.** The runner records the tool calls the model wanted to make and compares them to the expected ones, so an eval
run never writes to a database or sends a Telegram message. Scoring is deterministic code, not a second LLM judging the first.

### Run them

```bash
uv sync

# everything, without a running MCP server (tool definitions are built in-process)
uv run python -m evals.run_evals --defs local

# everything, against the running MCP server (the default, what the bot really sees)
docker compose up -d mcp-db mcp
uv run python -m evals.run_evals
```

Each run writes `evals/results/run_<timestamp>.json` (git-ignored) and prints one line per case plus an overall count.
A model key is needed: `CODEVECTOR_API_KEY` in `.env`, same as the bot.

| Command                                                   | What it does                                                                     |
| --------------------------------------------------------- | -------------------------------------------------------------------------------- |
| `uv run python -m evals.run_evals --defs local`           | All 104 cases, no server and no database needed                                  |
| `uv run python -m evals.run_evals --ids T1-019,T2-004`    | Only those cases, for debugging one prompt change                                |
| `uv run python -m evals.run_evals --limit 10`             | A quick smoke pass over the first 10                                             |
| `uv run python -m evals.run_evals --dry-run`              | Lists what would run, calls no model, costs nothing                              |
| `uv run python -m evals.run_evals --out evals/results/after.json` | Pick the result file name, handy for before/after                        |
| `uv run python evals/report.py evals/results/run_*.json`  | The report: per topic, tier and language, plus precision/recall/F1 per tool      |
| `uv run python evals/report.py before.json after.json`    | Two runs side by side with the pass-rate delta: did the prompt change help?      |
| `uv run python evals/report.py run.json --markdown evals/report.md` | Also writes the report as markdown                                      |
| `uv run python evals/validate_dataset.py`                 | Checks the dataset itself: unknown tools, bad arguments, wrong surface           |

Run `validate_dataset.py` after adding cases or renaming a tool: it reads the real tool signatures, so a case that no longer matches the
code fails before a single token is spent.

### What is covered

| Topic                 | Cases | Asks                                                                             |
| --------------------- | ----- | -------------------------------------------------------------------------------- |
| `T1_tool_selection`   | 36    | The right tool for the message: expense vs split vs report vs budget             |
| `T2_arguments`        | 26    | The right arguments: amount, category, date, period, who paid, how to split      |
| `T3_clarify_vs_guess` | 10    | Ask when the message is ambiguous instead of inventing an answer                 |
| `T4_off_topic`        | 20    | Refuse anything that is not expenses, and call no tool while doing it            |
| `T9_reimbursement`    | 12    | Work expenses, claims and policy questions go to the right reimbursement tool    |

Also split by **tier** (`real` dialogue vs `smoke`), **language** (English and Hinglish) and **surface** (private chat vs group chat, where
the model only sees `GROUP_TOOLS`). Cases carry `forbidden_tools` and `forbidden_args` so a dangerous call fails loudly, and off-topic
cases that produce no tool call at all are scored separately as `guardrail_saved` (production would drop that free text anyway).

Latest run: **103/104 (99.0%)**, full breakdown in [evals/report.md](evals/report.md). A single case walked through end to end, from
dataset row to verdict: [evals/HOW_A_CASE_RUNS.md](evals/HOW_A_CASE_RUNS.md).

## What changed recently

| Improvement                      | What it means                                                                                                                                                                                                                                                                                                                                  |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 🔒 **PII never leaves the box**  | Names, Telegram usernames and ids, group names, emails, phone numbers, UPI ids, bank account and card numbers, IFSC, PAN and Aadhaar are replaced with reversible tokens **before** any prompt reaches the LLM gateway, and restored the moment it answers. It applies to the chat agent, the statement parser, and the Finance Agent's policy parser, policy Q&A, claim review and manager chat. 8 tests in `tests/test_pii_masking.py` hold the boundary. |
| 🎯 **A 104-case eval suite**     | The dataset, runner, deterministic scorer and report above. The agent's tool choice is now a number that can be compared between prompt versions instead of a feeling.                                                                                                                                                                         |
| 🧾 **Richer reimbursements**     | More workflows and policy rules on the Finance Agent side, receipts attached to the right expense, and claims checked against the company's real policy.                                                                                                                                                                                       |
| 🖼️ **Presentation diagrams**     | Architecture, message state graph and claim lifecycle, in [docs/PRESENTATION_DIAGRAMS.md](docs/PRESENTATION_DIAGRAMS.md).                                                                                                                                                                                                                      |
| 🧰 **uv, ruff and prettier**     | The project moved to `uv` (`pyproject.toml` + `uv.lock`, extras per service), is linted and formatted with `ruff`, and markdown/JSON with `prettier`. One `uv sync` replaces the old requirements files.                                                                                                                                       |
| 📖 **The story written down**    | [Origin story](docs/ORIGIN_STORY.md), two blog drafts and code gists, so the design decisions are readable by someone who never opens the code.                                                                                                                                                                                                |

## Limits

- Friends must press Start before they can be messaged.
- A tool call can't depend on another tool's result in the same message (the AI picks all tools up front).
- The LLM gateway can be rate limited; the bot says so instead of hanging. One message is cut off after 60 seconds.
- Reminders run inside the MCP server: run a single instance of it (a second one would send them twice).
- Outside AI apps need a service credential from the operator for now; "Sign in with Telegram" (OAuth) is the next step, see [docs/MCP.md](docs/MCP.md#8-not-done-yet-sign-in-for-people-outside-telegram).
- Debts already marked "paid" are not netted, and the money owed to you can only be confirmed after the other person marks it paid.
- Work reimbursements: receipts are a yes/no answer (no photo reading yet), one company per person, and "paid" is marked by the manager. More in [docs/REIMBURSEMENT.md](docs/REIMBURSEMENT.md#limits-today).

## Story, blogs and gists

- 🌱 [Origin story](docs/ORIGIN_STORY.md): how five Python interns at Fission Labs went from a shared chai tab to a multi-agent system
- ✍️ Blogs: [Fission Labs style](docs/blog/fissionlabs-style.md) · [Medium style](docs/blog/medium-style.md)
- 🧩 Code gists ([sources](docs/gists/README.md)):

| Gist                       | Idea                                           |
| -------------------------- | ---------------------------------------------- |
| Architecture boundary test | Architecture rules that fail CI                |
| Pooled policy caps         | The model reads the policy, code does the sums |
| Signed webhook             | HMAC-signed, retried, idempotent decisions     |

## Team

Built by five Python interns at Fission Labs.

## More documentation

- 🏗️ [Architecture](docs/ARCHITECTURE.md): the two services, tokens, chat contexts, agent graph, outbox, data model, deployment, safety
- 🧾 [Work reimbursements](docs/REIMBURSEMENT.md): the Finance Agent, the manager's side, the A2A flow, setup and limits
- 🔌 [MCP server](docs/MCP.md): endpoints, tokens, the result format, asking the human, tools, running it
- 🔀 [Flows](docs/FLOWS.md): routing, expenses, splitting, the payment lifecycle, party netting, group setup and settle-up, statements, budgets
- 🧠 [State graph](docs/STATE_GRAPH.md): how the agent loops (agent → tools → respond), with real traces and every possible path
- 🎯 [Evals](evals/HOW_A_CASE_RUNS.md): one eval case from the dataset to the verdict · [latest report](evals/report.md)
