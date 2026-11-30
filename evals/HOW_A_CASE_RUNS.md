# How one eval case runs

This walks through one case, **T1-019** ("Surya paid 600 for ice cream" in a group chat), from the dataset to the
result file. The example output is from a local run where the case passed (result files in `evals/results/` are not
committed).

## Flow

```
 evals/golden_dataset.json
 ┌──────────────────────────────────────────────┐
 │ T1-019                                       │
 │  turns   : "Surya paid 600 for ice cream"    │
 │  context : group "Goa Trip", members         │
 │            Kiran, Surya, Ravi                │
 │  expect  : add_group_expense(600, "ice       │
 │            cream", paid_by="Surya")          │
 └───────┬───────────────────────────┬──────────┘
         │ turns + context           │ expect (kept aside,
         │                           │ the model never sees it)
         ▼                           │
 ┌───────────────────────────┐       │
 │ messages_for()            │       │
 │  SYSTEM: SYSTEM_PROMPT    │       │
 │   + date, friends,        │       │
 │   group "Goa Trip"        │       │
 │  USER: "Surya paid 600    │       │
 │         for ice cream"    │       │
 └─────────────┬─────────────┘       │
               │                     │
               │     ┌───────────────┴───────────┐
               │     │ local_tool_definitions()  │
               │     │  create_mcp() (no server, │
               │     │  no DB) → 48 tools        │
               │     │  group chat → keep the 6  │
               │     │  GROUP_TOOLS              │
               │     └─────────────┬─────────────┘
               │                   │ tools
               ▼                   ▼
 ┌──────────────────────────────────────────────┐
 │ LangChain (bind_tools + ainvoke)             │
 │  builds ONE HTTP request:                    │
 │  { model: dev-model-alpha, temperature: 0,   │
 │    messages: [system, user],                 │
 │    tools: [6 group tools] }                  │
 └──────────────────────┬───────────────────────┘
                        │ POST /chat/completions
                        ▼
 ┌──────────────────────────────────────────────┐
 │ dev-model-alpha (coding-gateway)             │
 │  reads the prompt and decides which tool     │
 │  to call; returns no text                    │
 └──────────────────────┬───────────────────────┘
                        │ response (~1 s)
                        ▼
 ┌──────────────────────────────────────────────┐
 │ calls_from()                                 │
 │  add_group_expense(amount=600,               │
 │    description="ice cream",                  │
 │    category="food", paid_by="Surya")         │
 │                                              │
 │  ✗ NOT executed: nothing is sent to the      │
 │    MCP server, no DB write                   │
 └──────────────────────┬───────────────────────┘
                        │ actual
                        ▼
 ┌──────────────────────────────────────────────┐
 │ judge(case, actual)      ◄─── expect ────────┘
 │  1. forbidden tool used?  no       ✓         │
 │  2. tool names match?     yes      ✓         │
 │  3. amount 600 = 600               ✓         │
 │     description contains           ✓         │
 │     "ice cream"                              │
 │     paid_by "Surya"                ✓         │
 │     category "food" → not checked            │
 └──────────────────────┬───────────────────────┘
                        │ PASS
                        ▼
 ┌──────────────────────────────────────────────┐
 │ results list → printed line                  │
 │  "[19/104] T1-019  PASS"                     │
 │  saved in evals/results/                     │
 │    run_<time>.json                           │
 └──────────────────────┬───────────────────────┘
                        │
                        ▼
                go to the next case (T1-020)
             one at a time, 104 times in a row
```

The dataset is used in two places: the **turns** go to the model, and **expect** goes straight to `judge()`. The
model's chosen tool call is only recorded and compared, never executed.

If a check fails, `judge()` stops at that check and marks the case **FAIL** with the reason. In one earlier run this
case stopped at check 2: the model called
`respond_to_user(kind="clarify", message="Was this shared with the group, and how should it be split?")` instead of
`add_group_expense`. The same case can pass in one run and fail in another, even at temperature 0.

## Stages in short

| Stage | Code | What happens |
|---|---|---|
| 1. Load the case | `load_cases()`, `select_cases()` | Reads `golden_dataset.json`; `--ids` / `--limit` pick which cases run. |
| 2. Build the messages | `system_prompt()`, `messages_for()` | Production `SYSTEM_PROMPT` filled with date, timezone, budgets, friends and the private/group context; dataset turns become user/assistant messages. |
| 3. Pick the tools | `local_tool_definitions()` or `McpGateway.list_tool_definitions()`, then `make_llm_for()` | Same tool definitions the bot uses; private chats see `PRIVATE_TOOLS`, group chats see `GROUP_TOOLS`. |
| 4. Call the model | `invoke_with_retry()` | One `POST /chat/completions` per case. Retries up to 3 times on rate-limit or timeout errors. |
| 5. Read the answer | `calls_from()` | Keeps each tool call's name and arguments. Tools are never executed. |
| 6. Score | `judge()` | Forbidden tools → forbidden text (clarify only) → off-topic rule → tool names → arguments. |
| 7. Save | `main()` | Prints one line per case and writes `evals/results/run_<time>.json`. |

## Where the tool definitions come from

- `--defs server` (default): fetched from the running MCP server through `McpGateway`.
- `--defs local`: built in-process with `create_mcp()` and `MCPServer.list_tools()`, converted with `llm_tool()`, with
  `platform_*` tools dropped. No server or database is needed.

## Run one case yourself

```
python -m evals.run_evals --defs local --ids T1-019 --out evals/results/one.json
```

This calls the model again and writes the result to `evals/results/one.json`. The result file stores only the extracted
tool calls and any text (`raw_content`), not the full model response.
