import asyncio
from dotenv import load_dotenv
from google.adk.runners import InMemoryRunner

load_dotenv()

from triage_router.agent import triage_router_agent


async def main():
    runner = InMemoryRunner(agent=triage_router_agent)
    user_query = (
        "Hi, I'm alice@acme.com. Our team is getting intermittent SSO login "
        "timeouts on the Web Dashboard this morning, and we need this looked at urgently."
    )
    await runner.run_debug(user_query)


if __name__ == "__main__":
    asyncio.run(main())
