import os
import uvicorn

from mcp.server.fastmcp import FastMCP


PORT = int(os.environ.get("PORT", "8000"))

mcp = FastMCP(
    "Career Assistant MCP",
    host="0.0.0.0",
    port=PORT,
    streamable_http_path="/mcp",
    stateless_http=True,
    json_response=True
)


@mcp.tool()
def health_check() -> dict:
    """Career Assistant MCP 서버의 실행 상태를 확인합니다."""

    return {
        "status": "success",
        "service": "Career Assistant MCP",
        "message": "MCP 서버가 정상적으로 작동하고 있습니다."
    }


mcp_app = mcp.streamable_http_app()


async def app(scope, receive, send):

    if scope["type"] == "http":
        if scope["path"] in ("/", "/mcp/"):
            scope = dict(scope)
            scope["path"] = "/mcp"
            scope["raw_path"] = b"/mcp"

    await mcp_app(scope, receive, send)


if __name__ == "__main__":
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=PORT
    )
