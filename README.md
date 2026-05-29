# jobber-mcp

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![MCP](https://img.shields.io/badge/MCP-compatible-green.svg)](https://modelcontextprotocol.io)

MCP server for [Jobber](https://getjobber.com), the dominant SMB home-service management platform (HVAC, plumbing, electrical, landscaping, cleaning, pest control, garage doors). 5 tools for AI receptionists, AI dispatchers, and AI sales agents to list and create clients, list and create jobs, and generate quotes against the Jobber GraphQL API.

As of May 2026, Jobber does not ship a public MCP server. A few community attempts exist (`BusyBee3333/mcpengine`, `opsconduit/jobber-mcp`, `benoit-554y/mcp-server-jobber`) but none have install-ready visibility. Shipped to track Jobber's public 2026 push toward AI Receptionist, Campaign Generator, and automated outbound for trades operators.

## The 5 tools

| Tool | Purpose | Operation |
|---|---|---|
| `list_clients` | Fetch a paginated list of clients in the Jobber CRM | Read |
| `create_client` | Register a new client (firstName, lastName required; email + phone optional) | Write |
| `list_jobs` | Query scheduled jobs with status filter (all, active, completed, archived) | Read |
| `create_job` | Generate a new work order linked to a client ID | Write |
| `create_quote` | Generate a new price estimate quote for a client | Write |

All write actions are gated by the Jobber OAuth scopes attached to the access token. The MCP server itself does not add a separate write-flag because Jobber's scope system is per-account and the operator controls it at token-issue time.

## Install

```bash
pip install jobber-mcp
```

## Configure

```bash
export JOBBER_ACCESS_TOKEN="your-jobber-oauth-access-token"
export JOBBER_API_VERSION="2024-04-02"   # optional, defaults to 2024-04-02
export JOBBER_API_BASE="https://api.getjobber.com/api/graphql"   # optional, defaults to production
```

Jobber uses OAuth 2.0 Authorization Code flow. This MCP server does NOT handle the OAuth dance itself (that requires a browser callback). The user obtains an access token via their Jobber developer account or via a separate OAuth helper, then passes it to this MCP via env var. The MCP just uses the token to call the GraphQL endpoint.

## Use with Claude Desktop

```json
{
  "mcpServers": {
    "jobber": {
      "command": "jobber-mcp",
      "env": {
        "JOBBER_ACCESS_TOKEN": "your-jobber-oauth-access-token",
        "JOBBER_API_VERSION": "2024-04-02"
      }
    }
  }
}
```

Restart Claude Desktop. The 5 Jobber tools are now available to the agent.

## Use case: AI receptionist + AI dispatcher + AI sales agent

Receptionist flow (inbound call):

1. Call `list_clients(limit=50)` to identify the caller in the existing CRM
2. If unknown, call `create_client(firstName, lastName, email, phone)` to capture them

Dispatcher flow (scheduling):

3. Call `list_jobs(limit=20, status="active")` to see what is already on the calendar
4. Call `create_job(client_id, title, instructions)` to book a new service job

Sales agent flow (estimate):

5. After a diagnostic call, agent calls `create_quote(client_id, title, message)` to send a price estimate to the client

## Architecture

- Public MIT-licensed wrapper around the Jobber GraphQL API
- Single endpoint: `POST https://api.getjobber.com/api/graphql`
- Async HTTP via `httpx`
- pydantic v2 input validation
- Two-header auth: `Authorization: Bearer ${token}` + `X-JOBBER-GRAPHQL-VERSION: ${date}`
- Date-based API versioning (Jobber's convention, defaults to 2024-04-02)
- Rate-limit aware: catches 429 from Rack::Attack, surfaces a clean error
- Distinguishes HTTP-level errors from GraphQL-level errors (returned in 200 OK responses with an `errors` array) from `userErrors` (validation / business-logic failures)

## Rate limits

Jobber's documented cap is 2,500 requests per 5-minute window per app + account. The client surfaces a clean `rate_limited` error on 429 so the calling agent can back off.

## Development

```bash
git clone https://github.com/NoBanks/jobber-mcp.git
cd jobber-mcp
pip install -e ".[dev]"
pytest
```

## License

MIT. See [LICENSE](LICENSE).

## Author

Ryan Hammer (NoBanks). Solo founder + engineer. Built this and 16 other MCP servers as part of a sprint to expose AI agent rails for the products and platforms shipping in 2026. Jobber MCP specifically tracks Jobber CEO Sam Pillar's public push toward AI Receptionist and automated outbound for small trades operators.

- GitHub: [@NoBanks](https://github.com/NoBanks)
- X/Twitter: [@livingagentic](https://x.com/livingagentic)
- Sites: [livingagentic.me](https://livingagentic.me), [nohumannearby.com](https://nohumannearby.com)

Open to AI engineering roles, contract or full-time, remote-only.
