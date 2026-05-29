"""Tool to list clients from Jobber CRM."""

from typing import Any

from jobber_mcp.schemas import ListClientsInput
from jobber_mcp.client import JobberClient


async def list_clients(client: JobberClient, input_data: ListClientsInput) -> dict[str, Any]:
    """Fetch a paginated list of clients from Jobber CRM.
    
    Args:
        client: JobberClient instance for making API calls.
        input_data: Input schema with optional limit parameter.
    
    Returns:
        Dictionary containing the list of clients or error information.
    """
    query = """
        query ListClients($limit: Int!) {
            clients(first: $limit) {
                nodes {
                    id
                    firstName
                    lastName
                    companyName
                    emails {
                        address
                    }
                    phoneNumbers {
                        number
                    }
                }
            }
        }
    """
    
    variables = {"limit": input_data.limit}
    
    result = await client.query(query, variables)
    
    if "errors" in result:
        return {
            "error": "graphql_errors",
            "details": result["errors"]
        }
    
    data = result.get("data", {})
    clients_data = data.get("clients", {})
    nodes = clients_data.get("nodes", [])
    
    formatted_clients = []
    for node in nodes:
        formatted_client = {
            "id": node.get("id", ""),
            "firstName": node.get("firstName", ""),
            "lastName": node.get("lastName", ""),
            "companyName": node.get("companyName", ""),
            "emails": node.get("emails", []),
            "phoneNumbers": node.get("phoneNumbers", [])
        }
        formatted_clients.append(formatted_client)
    
    return {"data": formatted_clients}
