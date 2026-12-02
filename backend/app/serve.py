"""The backend's entry point in the container: the API on port 8000 and, with MCP_ENABLED, the night loop's MCP
server on MCP_PORT (8001), in one process. The public nginx forwards only /api/* to port 8000."""
import asyncio

import uvicorn

from app.config import get_settings

API_PORT = 8000


def servers() -> list[uvicorn.Server]:
    out = [uvicorn.Server(uvicorn.Config("app.main:app", host="0.0.0.0", port=API_PORT))]
    settings = get_settings()
    if settings.mcp_enabled:
        from app.mcp_server import http_app

        out.append(uvicorn.Server(uvicorn.Config(http_app(), host="0.0.0.0", port=settings.mcp_port)))
    return out


async def main() -> None:
    # A stop signal reaches one server (the last to install its handler): the others follow it.
    running = servers()
    tasks = [asyncio.create_task(s.serve()) for s in running]
    await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
    for s in running:
        s.should_exit = True
    await asyncio.gather(*tasks)


if __name__ == "__main__":
    asyncio.run(main())
