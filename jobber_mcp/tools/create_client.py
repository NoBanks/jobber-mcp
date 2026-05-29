"""Create client tool for Jobber MCP server."""

from typing import Any
import json
from mcp.server.fastmcp import FastMCP

from jobber_mcp.schemas import CreateClientInput
from jobber_mcp.client import JobberClient, JobberAPIError


def register_create_client_tool(mcp: FastMCP) -> None:
    """Register the create_client tool with the MCP server."""

    @mcp.tool(
        name="create_client",
        description="Register a new client in the Jobber CRM. Used by AI receptionists to capture inbound caller details before scheduling a job."
    )
    async def create_client(
        firstName: str,
        lastName: str,
        email: str | None = None,
        phone: str | None = None
    ) -> str:
        """Create a new client in Jobber.

        Args:
            firstName: Client's first name (required)
            lastName: Client's last name (required)
            email: Client's email address (optional)
            phone: Client's phone number (optional)

        Returns:
            JSON string with created client details or error
        """
        mutation = (
            "mutation CreateClient($input: ClientCreateInput!) {\n"
            "  clientCreate(input: $input) {\n"
            "    client {\n"
            "      id\n"
            "      firstName\n"
            "      lastName\n"
            "    }\n"
            "    userErrors {\n"
            "      message\n"
            "    }\n"
            "  }\n"
            "}"
        )

        variables: dict[str, Any] = {
            "input": {
                "firstName": firstName,
                "lastName": lastName
            }
        }

        if email:
            variables["input"]["email"] = email
        if phone:
            variables["input"]["phone"] = phone

        try:
            client = JobberClient()
            response = await client.query(mutation, variables)

            if "errors" in response:
                return json.dumps({
                    "error": "GraphQL Error",
                    "details": response["errors"]
                })

            data = response.get("data", {})
            client_create = data.get("clientCreate", {})
            user_errors = client_create.get("userErrors", [])

            if user_errors:
                return json.dumps({
                    "error": "userErrors",
                    "details": user_errors
                })

            new_client = client_create.get("client", {})
            return json.dumps({
                "id": new_client.get("id"),
                "firstName": new_client.get("firstName"),
                "lastName": new_client.get("lastName")
            })

        except JobberAPIError as e:
            return json.dumps({
                "error": "API Error",
                "message": str(e)
            })
