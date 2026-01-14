"""
Thin entrypoint that hosts the FastMCP app defined in app.py.
"""

import sys
import uvicorn

from app import app, run_smoke_tests


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "test":
        run_smoke_tests()
    else:
        # Use FastMCP's http_app with SSE transport (what ChatGPT Connectors use)
        # SSE (Server-Sent Events) allows bidirectional MCP protocol over HTTP
        uvicorn.run(app.http_app(transport="sse"), host="0.0.0.0", port=8080)
