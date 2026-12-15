## Using It from llama-server

llama-server supports MCP servers natively. You can connect this server in two ways, depending on whether you want llama-server to manage the process or connect to an already-running instance.

### Option 1: Managed by llama-server (`--mcp-servers-config`)

With this approach, llama-server spawns this MCP server as a child process at startup. The server communicates via stdio (standard input/output), so no separate process management, no network configuration, and no CORS concerns.

**1. Create a configuration file** (e.g., `mcp.json`):

```json
{
  "mcpServers": {
    "basic-mcp-server": {
      "command": "uv",
      "args": ["run", "python", "main.py"],
      "cwd": "/path/to/BasicMCPServer",
      "env": {
        "PYTHONPATH": "."
      }
    }
  }
}
```

**2. Start llama-server with the config:**

```bash
llama-server -hf unsloth/Qwen4-35B-A3B-GGUF:UD-Q4_K_M --jinja --mcp-servers-config mcp.json
```

**3. Open the web UI** at `http://127.0.0.1:9931` — the tools are already available.

**How it works:**

- llama-server spawns the MCP server as a child process at startup
- It lists available tools via stdio (JSON-RPC), then stops the process
- When the model calls a tool, llama-server respawns the process on demand
- Tools appear as `<server>_<tool>` (e.g., `basic-mcp-server_web_search_ddg`)
- tool execution happens  **server-side** — no browser involvement in tool execution
- The child process runs with the same privileges as llama-server

**Advantages:**

- Simplest setup — one command, one config file
- No CORS issues (stdio transport, no HTTP)
- No need to manage the MCP server separately
- Works offline (no network between llama-server and the MCP server)

### Option 2: Running separately (HTTP transport)

If you prefer to run the MCP server independently — for example, in Docker, on a different machine, or shared across multiple llama-server instances — start it on its own and connect via the web UI.

**1. Start the MCP server:**

```bash
uv run python main.py
```

The server listens on `http://0.0.0.0:8000/mcp` (configurable via `BASIC_MCP_SERVER_PORT`).

**2. Start llama-server:**

```bash
llama-server -hf Qwen/Qwen4-35B-A3B-GGUF --jinja
```

**3. Connect from the web UI:**

- Open `http://127.0.0.1:8000`
- Go to the MCP / Tools panel
- Add a new server with URL: `http://127.0.0.1:8000/mcp`

**How it works:**

- The MCP client runs in the **browser** (the web UI)
- Tool calls go from the browser → MCP server over HTTP
- The agentic loop is coordinated **client-side** (in the browser tab)
- The model and inference still run locally via llama-server

**When to use this option:**

- You want to run the MCP server in Docker
- You want to share one MCP server across multiple llama-server instances
- You want to run the MCP server on a different machine
- You're developing or debugging the MCP server independently

**Note:** If the MCP server is on a different origin than the web UI, CORS applies. This repo adds CORS middleware (allow_origins=["*"]) in `main.py`, so browser clients work out of the box. If you encounter CORS issues, you can enable the proxy with `--webui-mcp-proxy` (and add `--webui-mcp-proxy-allow-private-urls` for local addresses), but this is rarely needed with FastMCP.

### Which option should you choose?

| | Option 1: `--mcp-servers-config` | Option 2: HTTP / Web UI |
|---|---|---|
| **Setup complexity** | One command + config file | Two processes to start |
| **Process management** | llama-server handles it | You manage it |
| **Transport** | stdio (no network) | HTTP |
| **CORS issues** | None | Possible (usually not with FastMCP) |
| **Agentic loop** | Server-side | Browser-side |
| **Sharing across instances** | No (one per llama-server) | Yes |
| **Docker / remote** | No | Yes |
| **Debugging** | Harder (child process) | Easier (independent) |

For most users, **Option 1 is recommended** — it's the simplest path to a working setup with no moving parts.
