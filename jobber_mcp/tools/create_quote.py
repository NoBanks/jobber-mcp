"""Tool: create_quote - Generate a new price estimate quote for a client."""

from typing import Any
import json

from mcp.server.fastmcp import FastMCP

from jobber_mcp.schemas import CreateQuoteInput
from jobber_mcp.client import JobberClient, JobberAPIError


def register_create_quote(mcp: FastMCP) -> None:
    """Register the create_quote tool with the MCP server."""

    @mcp.tool(
        name="create_quote",
        description="Generate a new price estimate quote for a client. Used by AI sales agents to send pricing proposals after diagnostic calls."
    )
    async def create_quote(input: CreateQuoteInput) -> str:
        """
        Create a new quote in Jobber.

        Args:
            input: CreateQuoteInput with client_id, title, and optional message

        Returns:
            JSON string with quote details or error
        """
        client = JobberClient()

        mutation = (
            "mutation CreateQuote($input: QuoteCreateInput!) {\n"
            "  quoteCreate(input: $input) {\n"
            "    quote {\n"
            "      id\n"
            "      quoteNumber\n"
            "      status\n"
            "      total\n"
            "    }\n"
            "    userErrors {\n"
            "      message\n"
            "    }\n"
            "  }\n"
            "}"
        )

        variables: dict[str, Any] = {
            "input": {
                "clientId": input.client_id,
                "title": input.title,
            }
        }

        if input.message:
            variables["input"]["message"] = input.message

        try:
            response = await client.query(mutation, variables)

            if "errors" in response:
                return json.dumps({
                    "error": "graphql_error",
                    "details": response["errors"]
                })

            data = response.get("data", {})
            quote_result = data.get("quoteCreate", {})

            user_errors = quote_result.get("userErrors", [])
            if user_errors:
                return json.dumps({
                    "error": "userErrors",
                    "details": user_errors
                })

            quote = quote_result.get("quote", {})
            if not quote:
                return json.dumps({
                    "error": "no_quote_created",
                    "details": "Quote creation failed with no error message"
                })

            return json.dumps({
                "data": {
                    "id": quote.get("id"),
                    "quoteNumber": quote.get("quoteNumber"),
                    "status": quote.get("status"),
                    "total": quote.get("total")
                }
            })

        except JobberAPIError as e:
            return json.dumps({
                "error": "api_error",
                "message": str(e)
            })
        except Exception as e:
            return json.dumps({
                "error": "unexpected_error",
                "message": str(e)
            })
