import os
from mcp.server.fastmcp import FastMCP

mcp = FastMCP(
    "Career Assistant MCP",
    host="0.0.0.0",
    port=int(os.environ.get("PORT", "8000")),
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


if __name__ == "__main__":
    mcp.run(transport="streamable-http")
