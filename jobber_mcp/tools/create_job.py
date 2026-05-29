"""Tool: create_job - Generate a new work order linked to a client ID."""

from typing import Any
from mcp.server.fastmcp import FastMCP

from jobber_mcp.schemas import CreateJobInput
from jobber_mcp.client import JobberClient, JobberAPIError

# GraphQL mutation for creating a job
CREATE_JOB_MUTATION = """mutation CreateJob($input: JobCreateInput!) {
  jobCreate(input: $input) {
    job {
      id
      title
      jobNumber
      status
    }
    userErrors {
      message
    }
  }
}"""


def register_create_job_tool(mcp: FastMCP) -> None:
    """Register the create_job tool with the MCP server."""

    @mcp.tool(
        name="create_job",
        description="Generate a new work order linked to a client ID. Used by AI dispatchers to book service jobs."
    )
    async def create_job(
        client_id: str,
        title: str,
        instructions: str | None = None
    ) -> str:
        """
        Create a new job in Jobber.

        Args:
            client_id: Encoded Jobber Client ID from list_clients.
            title: Job title / description.
            instructions: Optional job notes.

        Returns:
            JSON string with created job details or error.
        """
        client = JobberClient()

        variables = {
            "input": {
                "clientId": client_id,
                "title": title
            }
        }

        if instructions is not None:
            variables["input"]["instructions"] = instructions

        try:
            response = await client.query(
                query=CREATE_JOB_MUTATION,
                variables=variables
            )

            # Check for GraphQL-level errors in the response
            if "errors" in response:
                error_messages = [err.get("message", "Unknown error") for err in response["errors"]]
                return '{"error": "GraphQL error", "details": ' + str(error_messages) + '}'

            # Check for userErrors (validation/business logic errors)
            data = response.get("data", {})
            job_create_result = data.get("jobCreate", {})
            user_errors = job_create_result.get("userErrors", [])

            if user_errors:
                error_messages = [err.get("message", "Unknown error") for err in user_errors]
                return '{"error": "userErrors", "details": ' + str(error_messages) + '}'

            # Success - return job details
            job = job_create_result.get("job", {})
            result = {
                "id": job.get("id"),
                "title": job.get("title"),
                "jobNumber": job.get("jobNumber"),
                "status": job.get("status")
            }
            return str(result).replace("'", '"')

        except JobberAPIError as e:
            return '{"error": "JobberAPIError", "message": "' + str(e) + '"}'
        except Exception as e:
            return '{"error": "Unexpected error", "message": "' + str(e) + '"}'
