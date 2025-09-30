# entrypoint.py
import os
import importlib

# Try both FastMCP implementations (official SDK and fastmcp lib)
MCP1 = None  # official MCP SDK
MCP2 = None  # fastmcp library
try:
    from mcp.server.fastmcp import FastMCP as MCP1
except Exception:
    pass
try:
    from fastmcp import FastMCP as MCP2
except Exception:
    pass

mod = importlib.import_module("clearml_mcp.clearml_mcp")

def _is_server_obj(obj) -> bool:
    if obj is None:
        return False
    if MCP1 and isinstance(obj, MCP1):
        return True
    if MCP2 and isinstance(obj, MCP2):
        return True
    return hasattr(obj, "streamable_http_app")  # last resort

# 1) check common names; 2) fall back to scanning module attrs
server = None
for name in ("mcp", "server", "app"):
    cand = getattr(mod, name, None)
    if _is_server_obj(cand):
        server = cand
        break
if not server:
    for name in dir(mod):
        cand = getattr(mod, name, None)
        if _is_server_obj(cand):
            server = cand
            break
if not server:
    raise RuntimeError("No FastMCP server instance found in clearml_mcp.clearml_mcp")

# Build the ASGI app for Streamable HTTP at /mcp
mcp_app = server.streamable_http_app()

# Add a tiny health endpoint without changing /mcp routing
async def app(scope, receive, send):
    if scope.get("type") == "http" and scope.get("path") in ("/", "/healthz"):
        await send({
            "type": "http.response.start",
            "status": 200,
            "headers": [(b"content-type", b"text/plain; charset=utf-8")]
        })
        await send({"type": "http.response.body", "body": b"ok"})
        return
    # Delegate everything else (including /mcp) to the MCP app
    return await mcp_app(scope, receive, send)

if __name__ == "__main__":
    from uvicorn import run
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))  # Railway/Render set PORT
    run(app, host=host, port=port)
