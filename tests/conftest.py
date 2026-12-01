import asyncio
import os
import sys
from pathlib import Path

if (
    sys.platform == "win32"
):  # psycopg async (the bot's checkpointer) cannot run on the default Proactor loop
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())


def _load_test_database_urls() -> None:
    """Read TEST_*_DATABASE_URL from .env so `pytest` needs no shell setup.

    Only these three keys are taken, and a real environment variable always wins,
    so CI stays in control. Everything else in .env is ignored on purpose: the
    tests must not pick up the developer's own database or secrets.
    """
    env_file = Path(__file__).resolve().parent.parent / ".env"
    if not env_file.exists():
        return
    wanted = {
        "TEST_MCP_DATABASE_URL",
        "TEST_BOT_DATABASE_URL",
        "TEST_FINANCE_DATABASE_URL",
    }
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("\"'")
        if key in wanted and value:
            os.environ.setdefault(key, value)


_load_test_database_urls()

# The MCP server reads its settings when imported, so the test configuration is set first.
os.environ["MCP_DATABASE_URL"] = os.environ.get(
    "TEST_MCP_DATABASE_URL",
    "postgresql+asyncpg://expense:expense@localhost:5432/expense_mcp_test",
)
os.environ["MCP_BOT_CLIENT_SECRET"] = "test-bot-secret"
os.environ["MCP_PUBLIC_URL"] = "http://testserver"
os.environ["MCP_REMINDERS_ENABLED"] = "false"
os.environ["MCP_ENV"] = "dev"
os.environ["MCP_ALLOWED_TELEGRAM_IDS"] = ""
os.environ.update(
    {
        "MCP_CURRENCY_SYMBOL": "₹",
        "MCP_TIMEZONE": "Asia/Kolkata",
        "MCP_BUDGET_ALERT_THRESHOLDS": "50,80,100",
        "MCP_REMINDER_EVERY_HOURS": "48",
        "MCP_ASK_GROUP_MIN_PEOPLE": "4",
    }
)  # whatever the developer's own .env says

# the reimbursement tests run the tracker and the Finance Agent together, each trusting the other
os.environ["MCP_FINANCE_AGENT_URL"] = "http://finance.test"
os.environ["MCP_FINANCE_WEBHOOK_SECRET"] = "test-webhook-secret"
os.environ.setdefault(
    "FINANCE_DATABASE_URL",
    os.environ.get(
        "TEST_FINANCE_DATABASE_URL",
        "postgresql+asyncpg://expense:expense@localhost:5432/expense_finance_test",
    ),
)
os.environ.update(
    {
        "FINANCE_WEBHOOK_SECRET": "test-webhook-secret",
        "FINANCE_PUBLIC_URL": "http://finance.test",
        "FINANCE_TRUSTED_ISSUER": "http://testserver",
        "FINANCE_TRACKER_WEBHOOK_URL": "http://testserver/a2a/webhook",
        "FINANCE_CODEVECTOR_API_KEY": "",
        "FINANCE_CURRENCY_SYMBOL": "₹",
        "FINANCE_ALLOWED_MANAGER_IDS": "",
    }
)

import pytest  # noqa: E402

from tests.harness import Harness  # noqa: E402


@pytest.fixture(scope="session")
async def harness():
    from mcp_server.server import create_app

    h = Harness(create_app())
    await h.start("test-bot-secret")
    yield h
    await h.stop()


@pytest.fixture
async def alice(harness):
    return await harness.person("Alice")


@pytest.fixture
async def bob(harness):
    return await harness.person("Bob")
