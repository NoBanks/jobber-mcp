"""Jobber MCP Server - MCP server for Jobber home-service management platform."""

import os
import json
import asyncio
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from .client import JobberClient, JobberAPIError
from .schemas import (
    ListClientsInput,
    CreateClientInput,
    ListJobsInput,
    CreateJobInput,
    CreateQuoteInput,
)


APP_NAME = "jobber-mcp"
VERSION = "0.1.0"

server = Server(APP_NAME)


def _build_tool_list() -> list[Tool]:
    """Define the 5 MCP tools for Jobber."""
    return [
        Tool(
            name="list_clients",
            description="Fetch a paginated list of clients currently in the Jobber CRM. Used by AI receptionists to identify an inbound caller.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "default": 50,
                        "minimum": 1,
                        "maximum": 100,
                        "description": "Maximum number of clients to return",
                    }
                },
                "required": [],
            },
        ),
        Tool(
            name="create_client",
            description="Register a new client in the Jobber CRM. Used by AI receptionists to capture inbound caller details before scheduling a job.",
            inputSchema={
                "type": "object",
                "properties": {
                    "firstName": {"type": "string", "description": "Client first name"},
                    "lastName": {"type": "string", "description": "Client last name"},
                    "email": {"type": "string", "description": "Client email address"},
                    "phone": {"type": "string", "description": "Client phone number"},
                },
                "required": ["firstName", "lastName"],
            },
        ),
        Tool(
            name="list_jobs",
            description="Query scheduled jobs by status. Used by AI dispatchers to see what is on the calendar.",
            inputSchema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "default": 20,
                        "minimum": 1,
                        "maximum": 100,
                        "description": "Maximum number of jobs to return",
                    },
                    "status": {
                        "type": "string",
                        "enum": ["all", "active", "completed", "archived"],
                        "default": "active",
                        "description": "Filter jobs by status",
                    },
                },
                "required": [],
            },
        ),
        Tool(
            name="create_job",
            description="Generate a new work order linked to a client ID. Used by AI dispatchers to book service jobs.",
            inputSchema={
                "type": "object",
                "properties": {
                    "client_id": {
                        "type": "string",
                        "description": "Encoded Jobber Client ID from list_clients",
                    },
                    "title": {"type": "string", "description": "Job title / description"},
                    "instructions": {
                        "type": "string",
                        "description": "Optional job notes and instructions",
                    },
                },
                "required": ["client_id", "title"],
            },
        ),
        Tool(
            name="create_quote",
            description="Generate a new price estimate quote for a client. Used by AI sales agents to send pricing proposals after diagnostic calls.",
            inputSchema={
                "type": "object",
                "properties": {
                    "client_id": {"type": "string", "description": "Client ID"},
                    "title": {"type": "string", "description": "Quote title"},
                    "message": {
                        "type": "string",
                        "description": "Memo to the client",
                    },
                },
                "required": ["client_id", "title"],
            },
        ),
    ]


@server.list_tools()
async def list_tools() -> list[Tool]:
    """List all available MCP tools."""
    return _build_tool_list()


@server.call_tool()
async def call_tool(name: str, arguments: dict[str, Any]) -> list[TextContent]:
    """Handle tool calls for Jobber operations."""
    client = JobberClient()

    if name == "list_clients":
        return await _list_clients(client, arguments)
    elif name == "create_client":
        return await _create_client(client, arguments)
    elif name == "list_jobs":
        return await _list_jobs(client, arguments)
    elif name == "create_job":
        return await _create_job(client, arguments)
    elif name == "create_quote":
        return await _create_quote(client, arguments)
    else:
        return [TextContent(type="text", text=json.dumps({"error": "Unknown tool: " + name}))]


async def _list_clients(client: JobberClient, arguments: dict[str, Any]) -> list[TextContent]:
    """Fetch paginated list of clients."""
    try:
        parsed = ListClientsInput(**arguments)
        query = """
        query ListClients($limit: Int!) {
            clients(first: $limit) {
                nodes {
                    id
                    firstName
                    lastName
                    companyName
                    emails { address }
                    phoneNumbers { number }
                }
            }
        }
        """
        variables = {"limit": parsed.limit}
        result = await client.query(query, variables)

        if "errors" in result:
            return [TextContent(type="text", text=json.dumps({"error": "GraphQL errors", "details": result["errors"]}))]

        clients = result.get("data", {}).get("clients", {}).get("nodes", [])
        return [TextContent(type="text", text=json.dumps({"data": clients}))]
    except JobberAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "Unexpected error", "details": str(e)}))]


async def _create_client(client: JobberClient, arguments: dict[str, Any]) -> list[TextContent]:
    """Register a new client in Jobber CRM."""
    try:
        parsed = CreateClientInput(**arguments)
        query = """
        mutation CreateClient($input: ClientCreateInput!) {
            clientCreate(input: $input) {
                client { id firstName lastName }
                userErrors { message }
            }
        }
        """
        input_data = {"firstName": parsed.firstName, "lastName": parsed.lastName}
        if parsed.email:
            input_data["email"] = parsed.email
        if parsed.phone:
            input_data["phone"] = parsed.phone

        variables = {"input": input_data}
        result = await client.query(query, variables)

        if "errors" in result:
            return [TextContent(type="text", text=json.dumps({"error": "GraphQL errors", "details": result["errors"]}))]

        data = result.get("data", {}).get("clientCreate", {})
        user_errors = data.get("userErrors", [])
        if user_errors:
            return [TextContent(type="text", text=json.dumps({"error": "userErrors", "details": user_errors}))]

        client_data = data.get("client", {})
        return [TextContent(type="text", text=json.dumps({"data": client_data}))]
    except JobberAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "Unexpected error", "details": str(e)}))]


async def _list_jobs(client: JobberClient, arguments: dict[str, Any]) -> list[TextContent]:
    """Query scheduled jobs by status."""
    try:
        parsed = ListJobsInput(**arguments)
        query = """
        query ListJobs($limit: Int!) {
            jobs(first: $limit) {
                nodes {
                    id
                    title
                    jobNumber
                    status
                    startAt
                    endAt
                    client { id firstName lastName }
                }
            }
        }
        """
        variables = {"limit": parsed.limit}
        result = await client.query(query, variables)

        if "errors" in result:
            return [TextContent(type="text", text=json.dumps({"error": "GraphQL errors", "details": result["errors"]}))]

        jobs = result.get("data", {}).get("jobs", {}).get("nodes", [])
        return [TextContent(type="text", text=json.dumps({"data": jobs}))]
    except JobberAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "Unexpected error", "details": str(e)}))]


async def _create_job(client: JobberClient, arguments: dict[str, Any]) -> list[TextContent]:
    """Generate a new work order linked to a client."""
    try:
        parsed = CreateJobInput(**arguments)
        query = """
        mutation CreateJob($input: JobCreateInput!) {
            jobCreate(input: $input) {
                job { id title jobNumber status }
                userErrors { message }
            }
        }
        """
        input_data = {"clientId": parsed.client_id, "title": parsed.title}
        if parsed.instructions:
            input_data["instructions"] = parsed.instructions

        variables = {"input": input_data}
        result = await client.query(query, variables)

        if "errors" in result:
            return [TextContent(type="text", text=json.dumps({"error": "GraphQL errors", "details": result["errors"]}))]

        data = result.get("data", {}).get("jobCreate", {})
        user_errors = data.get("userErrors", [])
        if user_errors:
            return [TextContent(type="text", text=json.dumps({"error": "userErrors", "details": user_errors}))]

        job_data = data.get("job", {})
        return [TextContent(type="text", text=json.dumps({"data": job_data}))]
    except JobberAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "Unexpected error", "details": str(e)}))]


async def _create_quote(client: JobberClient, arguments: dict[str, Any]) -> list[TextContent]:
    """Generate a new price estimate quote for a client."""
    try:
        parsed = CreateQuoteInput(**arguments)
        query = """
        mutation CreateQuote($input: QuoteCreateInput!) {
            quoteCreate(input: $input) {
                quote { id quoteNumber status total }
                userErrors { message }
            }
        }
        """
        input_data = {"clientId": parsed.client_id, "title": parsed.title}
        if parsed.message:
            input_data["message"] = parsed.message

        variables = {"input": input_data}
        result = await client.query(query, variables)

        if "errors" in result:
            return [TextContent(type="text", text=json.dumps({"error": "GraphQL errors", "details": result["errors"]}))]

        data = result.get("data", {}).get("quoteCreate", {})
        user_errors = data.get("userErrors", [])
        if user_errors:
            return [TextContent(type="text", text=json.dumps({"error": "userErrors", "details": user_errors}))]

        quote_data = data.get("quote", {})
        return [TextContent(type="text", text=json.dumps({"data": quote_data}))]
    except JobberAPIError as e:
        return [TextContent(type="text", text=json.dumps({"error": str(e)}))]
    except Exception as e:
        return [TextContent(type="text", text=json.dumps({"error": "Unexpected error", "details": str(e)}))]


async def main_async():
    """Async main entry point for the MCP server."""
    async with stdio_server() as (read_stream, write_stream):
        await server.run(
            read_stream,
            write_stream,
            server.create_initialization_options(),
        )


def main_sync():
    """Sync wrapper for console script entry point."""
    asyncio.run(main_async())


if __name__ == "__main__":
    main_sync()
