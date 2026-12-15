# BasicMCPServer

A minimal MCP (Model Context Protocol) server that provides web search and web fetching capabilities.

- **Web Search**: Search the web using DuckDuckGo or Bing and retrieve titles, URLs, and snippets.
- **Web Fetch**: Fetch a webpage and extract its main content as clean Markdown using Trafilatura.
- **Web Fetch PDF**: Fetch a PDF file from a URL and return its binary content unaltered using httpx.

## How It Works

```mermaid
sequenceDiagram
    participant Client as LLM Inference Client (e.g. llama-server)
    participant MCP as BasicMCPServer MCP Server (this project)
    participant Web as Web (DuckDuckGo / Bing)
    Note over Client, MCP: MCP Protocol (HTTP/JSON-RPC)
    Client->>MCP: list_tools()
    MCP-->>Client: returns [web_search, web_fetch, web_fetch_pdf, ...]
    Client->>MCP: call_tool("web_search", {query: "something"})
    activate MCP
    MCP->>Web: query search engine
    activate Web
    Web-->>MCP: search results
    deactivate Web
    MCP-->>Client: tool output (search results)
    deactivate MCP
    Client->>MCP: call_tool("web_fetch", {url: "https://example.com"})
    activate MCP
    MCP->>Web: fetch content
    activate Web
    Web-->>MCP: webpage content
    deactivate Web
    MCP-->>Client: tool output (clean Markdown)
    deactivate MCP
    Client->>MCP: call_tool("web_fetch_pdf", {url: "https://example.com/doc.pdf"})
    activate MCP
    MCP->>Web: fetch PDF
    activate Web
    Web-->>MCP: PDF binary content
    deactivate Web
    MCP-->>Client: tool output (binary PDF)
    deactivate MCP
    Note over Client: LLM processes content
```

## Quick Start

Ensure you have Python 3.12+ and `uv` installed.

```bash
uv sync
uv run python main.py
```

The server will be available via HTTP at `http://localhost:8000/mcp`. If running in a container, use `http://<host>:8000/mcp`.

## Testing

```bash
uv run python -m pytest
```

Run only unit tests:

```bash
uv run python -m pytest tests/test_main.py
```

Run only integration tests:

```bash
uv run python -m pytest tests/test_integration.py
```

Run a specific test:

```bash
uv run python -m pytest tests/test_main.py::test_web_fetch_pdf_success
```

### Test Suite Overview

| Test File | Purpose | Test Count |
|-----------|---------|------------|
| `tests/test_main.py` | Unit tests for individual tool functions with mocked dependencies | 9 |
| `tests/test_mcp_tools.py` | Tests for MCP tool registration and metadata | 1 |
| `tests/test_integration.py` | Integration tests with real external services | 7 |

### Unit Tests (mocked dependencies)

| Test Name | Description | Mocked Dependency |
|-----------|-------------|-------------------|
| `test_web_search_success` | Verifies successful web search with mocked DDGS | DDGS |
| `test_web_search_empty` | Verifies handling of empty search results | DDGS |
| `test_web_fetch_success` | Verifies successful webpage content extraction | trafilatura |
| `test_web_fetch_failed_download` | Verifies handling of failed URL fetch | trafilatura |
| `test_web_fetch_no_content` | Verifies handling of pages with no extractable content | trafilatura |
| `test_web_fetch_pdf_success` | Verifies successful PDF download | httpx.Client |
| `test_web_fetch_pdf_http_error` | Verifies HTTP error handling for PDF fetch | httpx.Client |
| `test_web_fetch_pdf_timeout_error` | Verifies timeout handling for PDF fetch | httpx.Client |
| `test_web_fetch_pdf_request_error` | Verifies request error handling for PDF fetch | httpx.Client |

### MCP Tool Registration Tests

| Test Name | Description |
|-----------|-------------|
| `test_mcp_tools_registered` | Verifies all tools are registered with correct names and descriptions |

### Integration Tests (real external services)

| Test Name | Description | External Service |
|-----------|-------------|------------------|
| `test_ddgs_direct_integration` | Direct DDGS library integration test | DuckDuckGo |
| `test_web_search_ddg_tool_integration` | MCP tool integration with DuckDuckGo | DuckDuckGo |
| `test_web_search_bing_tool_integration` | MCP tool integration with Bing | Bing |
| `test_web_fetch_direct` | Direct web_fetch function integration test | example.com |
| `test_web_fetch_tool_integration` | MCP tool integration with trafilatura | python.org |
| `test_web_fetch_pdf_direct` | Direct web_fetch_pdf function integration test | W3C test PDF |
| `test_web_fetch_pdf_tool_integration` | MCP tool integration with httpx | W3C test PDF |

## Project Structure

- `main.py`: Entry point containing the FastMCP server definition and tools.
- `pyproject.toml`: Project configuration and dependencies.
- `tests/`: Test suite.
- `embedder/`: Optional directory for embedding functionality.
- `Dockerfile` & `docker-compose.yml`: Containerization configuration.

## Docker

To run this server in a production environment, build the Docker image and expose port 8000 so that `llama-server` can call the MCP endpoint at `http://<host>:8000/mcp`.

**Build the image:**

```bash
docker build -t basic-mcp-server .
```

**Run the container:**

```bash
docker run -d --name basic-mcp-server -p 8000:8000 basic-mcp-server
```

Alternatively, use `docker-compose`:

```bash
docker-compose up -d
```

The container will listen on `0.0.0.0:8000` and expose the MCP endpoint at `/mcp`. Verify with:

```bash
curl http://localhost:8000/mcp
```

Adjust the host in `main.py` if you need a different binding address.

## Configuration

The server uses Pydantic's `BaseSettings` to read configuration from environment variables with the `BASIC_MCP_SERVER_` prefix:

| Variable | Default | Description |
|----------|---------|-------------|
| `BASIC_MCP_SERVER_HOST` | `0.0.0.0` | Server bind address |
| `BASIC_MCP_SERVER_PORT` | `8000` | Server port |
| `BASIC_MCP_SERVER_SERVER_NAME` | `Local Web Search` | MCP server name |

Set them in your shell or `.env` file before running:

```bash
export BASIC_MCP_SERVER_PORT=9000
uv run python main.py
```

## MCP Client Configuration

### Local (direct process)

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "basic-mcp-server": {
        "type": "local",
        "command": ["uv", "run", "python", "main.py"],
        "env": {
          "PYTHONPATH": ".",
          "BASIC_MCP_SERVER_HOST": "0.0.0.0",
          "BASIC_MCP_SERVER_PORT": "8000"
        }
      }
    }
  }
}
```

### Remote (Docker / separate host)

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "basic-mcp-server": {
        "type": "remote",
        "url": "http://localhost:8000/mcp"
      }
    }
  }
}
```

## Notes

- **Google Search** is not included: the Google Custom Search JSON API is closed to new customers (since August 2026) and will be discontinued on January 1, 2027.
- **Future integrations under consideration:**
  - **SearXNG** — self-hosted metasearch engine that aggregates results from Google, Brave, Wikipedia, and 250+ other services. No API key, no quotas, privacy-focused.
  - **Brave Search** — independent web index with a free tier (~1,000 queries/month).
  - **Tavily** — search API designed for AI agents, with extracted page content in results.
- The current DuckDuckGo and Bing integrations require no API keys and have no usage quotas.

## Security Considerations

This server is designed to run **locally** — on your machine or a trusted LAN — as a companion to a local LLM inference server (e.g., llama-server). It does not include authentication by design.

### Why no authentication?

| Factor | Rationale |
|--------|-----------|
| **Deployment context** | Binds to localhost or LAN; not intended for public internet exposure |
| **Client** | Only a trusted local MCP client connects (llama-server, or similar) |
| **Data sensitivity** | The server is stateless — it queries public search engines and returns results. No user data is stored or processed |
| **Capabilities** | Read-only tools only (`web_search`, `web_fetch`, `web_fetch_pdf`). No file system access, no shell execution, no data modification |
| **Rate limiting** | Handled upstream by DuckDuckGo and Bing |

### Recommended deployment practices

- **Local use (recommended):** Bind to `127.0.0.1` or use `--mcp-servers-config` with llama-server (stdio transport — no network exposure at all)
- **LAN use:** If you need other machines on your network to access it, ensure the network is trusted and firewalled
- **Public internet (not recommended):** If you ever expose this server publicly, add authentication (API key, reverse proxy with auth, or VPN) — but this use case is out of scope for this project

### When would you add authentication?

- If you deploy on a public server or VPS
- If you extend the server with write capabilities (file system, databases, APIs that modify state)
- If you run it in a multi-tenant or shared environment
- If you add tools that access private or sensitive data

## References

- [Model Context Protocol (MCP) Specification](https://modelcontextprotocol.io/)
- [FastMCP](https://github.com/jlowin/fastmcp) — High-level Python framework for building MCP servers and clients
- [llama.cpp](https://github.com/ggml-org/llama.cpp) — LLM inference in C/C++, includes `llama-server` with MCP support
- [ddgs](https://github.com/deedy5/ddgs) — Metasearch library aggregating results from DuckDuckGo, Bing, and other search services
- [Trafilatura](https://github.com/adbar/trafilatura) — Python package for web text extraction and Markdown conversion
- [SearXNG](https://github.com/searxng/searxng) — Free, self-hosted metasearch engine aggregating 250+ search services
- [Brave Search API](https://brave.com/search/api/) — Independent web index with 40B+ pages
- [Tavily](https://www.tavily.com/) — Real-time search engine built for AI agents
