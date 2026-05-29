"""Jobber API client for GraphQL operations."""

import os
from typing import Any

import httpx

API_BASE = os.getenv("JOBBER_API_BASE", "https://api.getjobber.com/api/graphql")
API_VERSION = os.getenv("JOBBER_API_VERSION", "2024-04-02")


class JobberAPIError(Exception):
    """Exception raised for Jobber API errors."""

    def __init__(self, message: str, errors: list | None = None) -> None:
        self.message = message
        self.errors = errors or []
        super().__init__(self.message)


class JobberClient:
    """Async client for Jobber GraphQL API."""

    def __init__(self) -> None:
        self.access_token = os.getenv("JOBBER_ACCESS_TOKEN")
        if not self.access_token:
            raise ValueError("JOBBER_ACCESS_TOKEN environment variable is required")
        self.api_base = API_BASE
        self.api_version = API_VERSION

    def _get_headers(self) -> dict[str, str]:
        return {
            "Authorization": "Bearer " + self.access_token,
            "X-JOBBER-GRAPHQL-VERSION": self.api_version,
            "Content-Type": "application/json",
        }

    async def query(
        self,
        graphql_query: str,
        variables: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Execute a GraphQL query or mutation against the Jobber API."""
        body: dict[str, Any] = {"query": graphql_query}
        if variables is not None:
            body["variables"] = variables

        async with httpx.AsyncClient() as client:
            try:
                response = await client.post(
                    self.api_base,
                    json=body,
                    headers=self._get_headers(),
                    timeout=30.0,
                )
            except httpx.TimeoutException as e:
                raise JobberAPIError("Request timed out: " + str(e)) from e
            except httpx.RequestError as e:
                raise JobberAPIError("Request failed: " + str(e)) from e

            if response.status_code == 429:
                raise JobberAPIError(
                    "Rate limited: Jobber caps at 2500 req/5min per app/account"
                )

            if response.status_code >= 400:
                raise JobberAPIError(
                    "HTTP error " + str(response.status_code) + ": " + response.text
                )

            try:
                data = response.json()
            except Exception as e:
                raise JobberAPIError("Failed to parse JSON response: " + str(e)) from e

            if "errors" in data and data["errors"]:
                error_messages = [err.get("message", "Unknown error") for err in data["errors"]]
                raise JobberAPIError(
                    "GraphQL errors: " + "; ".join(error_messages),
                    errors=data["errors"],
                )

            return data.get("data", {})
