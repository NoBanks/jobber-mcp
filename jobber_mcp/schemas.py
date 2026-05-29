"""Pydantic v2 schemas for Jobber MCP tools."""

from typing import Optional, List
from pydantic import BaseModel, Field


class ListClientsInput(BaseModel):
    """Input schema for list_clients tool."""
    limit: int = Field(default=50, ge=1, le=100, description="Maximum number of clients to return")


class CreateClientInput(BaseModel):
    """Input schema for create_client tool."""
    firstName: str = Field(..., description="Client first name")
    lastName: str = Field(..., description="Client last name")
    email: Optional[str] = Field(default=None, description="Client email address")
    phone: Optional[str] = Field(default=None, description="Client phone number")


class ListJobsInput(BaseModel):
    """Input schema for list_jobs tool."""
    limit: int = Field(default=20, ge=1, le=100, description="Maximum number of jobs to return")
    status: str = Field(
        default="active",
        description="Job status filter",
        pattern="^(all|active|completed|archived)$"
    )


class CreateJobInput(BaseModel):
    """Input schema for create_job tool."""
    client_id: str = Field(..., description="Encoded Jobber Client ID from list_clients")
    title: str = Field(..., description="Job title or description")
    instructions: Optional[str] = Field(default=None, description="Optional job notes")


class CreateQuoteInput(BaseModel):
    """Input schema for create_quote tool."""
    client_id: str = Field(..., description="Encoded Jobber Client ID")
    title: str = Field(..., description="Quote title")
    message: Optional[str] = Field(default=None, description="Memo to the client")


class ClientEmail(BaseModel):
    """Email address structure from Jobber API."""
    address: str


class ClientPhoneNumber(BaseModel):
    """Phone number structure from Jobber API."""
    number: str


class ClientSummary(BaseModel):
    """Minimal client info for nested responses."""
    id: str
    firstName: str
    lastName: str


class Client(BaseModel):
    """Full client object from Jobber API."""
    id: str
    firstName: str
    lastName: str
    companyName: Optional[str] = None
    emails: List[ClientEmail] = []
    phoneNumbers: List[ClientPhoneNumber] = []


class Job(BaseModel):
    """Job object from Jobber API."""
    id: str
    title: str
    jobNumber: str
    status: str
    startAt: Optional[str] = None
    endAt: Optional[str] = None
    client: Optional[ClientSummary] = None


class Quote(BaseModel):
    """Quote object from Jobber API."""
    id: str
    quoteNumber: str
    status: str
    total: Optional[float] = None


class UserError(BaseModel):
    """GraphQL user error from Jobber API."""
    message: str


class CreateResult(BaseModel):
    """Standard create mutation result wrapper."""
    userErrors: List[UserError] = []
