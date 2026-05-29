"""Tool: list_jobs - Query scheduled jobs by status."""

from typing import Any
import json

from mcp.server.fastmcp import FastMCP

from jobber_mcp.schemas import ListJobsInput
from jobber_mcp.client import JobberClient, JobberAPIError


def register_list_jobs_tool(mcp: FastMCP) -> None:
    """Register the list_jobs tool with the MCP server."""

    @mcp.tool(
        name="list_jobs",
        description="Query scheduled jobs by status. Used by AI dispatchers to see what is on the calendar."
    )
    async def list_jobs(
        limit: int = 20,
        status: str = "active"
    ) -> str:
        """
        List jobs from Jobber by status.

        Args:
            limit: Maximum number of jobs to return (default 20, max 100).
            status: Job status filter. One of: all, active, completed, archived.

        Returns:
            JSON string with job list or error.
        """
        client = JobberClient()

        query = (
            "query ListJobs($limit: Int!) {\n"
            "  jobs(first: $limit) {\n"
            "    nodes {\n"
            "      id\n"
            "      title\n"
            "      jobNumber\n"
            "      status\n"
            "      startAt\n"
            "      endAt\n"
            "      client {\n"
            "        id\n"
            "        firstName\n"
            "        lastName\n"
            "      }\n"
            "    }\n"
            "  }\n"
            "}"
        )

        variables: dict[str, Any] = {"limit": limit}

        try:
            response = await client.query(query, variables)

            if "errors" in response:
                return json.dumps({
                    "error": "graphql_error",
                    "details": response["errors"]
                })

            data = response.get("data", {})
            jobs_result = data.get("jobs", {})
            nodes = jobs_result.get("nodes", [])

            if status != "all":
                filtered = [n for n in nodes if str(n.get("status", "")).lower() == status.lower()]
            else:
                filtered = nodes

            formatted_jobs = []
            for node in filtered:
                formatted_jobs.append({
                    "id": node.get("id", ""),
                    "title": node.get("title", ""),
                    "jobNumber": node.get("jobNumber", ""),
                    "status": node.get("status", ""),
                    "startAt": node.get("startAt"),
                    "endAt": node.get("endAt"),
                    "client": node.get("client")
                })

            return json.dumps({"data": formatted_jobs})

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
