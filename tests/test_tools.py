"""Tests for jobber-mcp tool input schemas."""

import pytest
from pydantic import ValidationError

from jobber_mcp.schemas import (
    ListClientsInput,
    CreateClientInput,
    ListJobsInput,
    CreateJobInput,
    CreateQuoteInput,
)


class TestListClientsInput:
    def test_default_limit(self):
        inp = ListClientsInput()
        assert inp.limit == 50

    def test_explicit_limit(self):
        inp = ListClientsInput(limit=10)
        assert inp.limit == 10

    def test_limit_below_minimum_rejected(self):
        with pytest.raises(ValidationError):
            ListClientsInput(limit=0)

    def test_limit_above_maximum_rejected(self):
        with pytest.raises(ValidationError):
            ListClientsInput(limit=200)


class TestCreateClientInput:
    def test_requires_first_and_last_name(self):
        with pytest.raises(ValidationError):
            CreateClientInput()

    def test_minimal_input(self):
        inp = CreateClientInput(firstName="Sam", lastName="Pillar")
        assert inp.firstName == "Sam"
        assert inp.lastName == "Pillar"
        assert inp.email is None
        assert inp.phone is None

    def test_full_input(self):
        inp = CreateClientInput(
            firstName="Sam",
            lastName="Pillar",
            email="sam@example.com",
            phone="555-1234",
        )
        assert inp.email == "sam@example.com"


class TestListJobsInput:
    def test_defaults(self):
        inp = ListJobsInput()
        assert inp.limit == 20
        assert inp.status == "active"

    def test_status_enum_active(self):
        inp = ListJobsInput(status="active")
        assert inp.status == "active"

    def test_status_enum_all(self):
        inp = ListJobsInput(status="all")
        assert inp.status == "all"

    def test_status_enum_invalid_rejected(self):
        with pytest.raises(ValidationError):
            ListJobsInput(status="bogus")


class TestCreateJobInput:
    def test_requires_client_id_and_title(self):
        with pytest.raises(ValidationError):
            CreateJobInput()

    def test_minimal_input(self):
        inp = CreateJobInput(client_id="Z2lkOi8vSm9iYmVyL0NsaWVudC8x", title="Furnace tune-up")
        assert inp.title == "Furnace tune-up"
        assert inp.instructions is None

    def test_with_instructions(self):
        inp = CreateJobInput(
            client_id="Z2lkOi8vSm9iYmVyL0NsaWVudC8x",
            title="Furnace tune-up",
            instructions="Customer reports rattling on startup.",
        )
        assert "rattling" in inp.instructions


class TestCreateQuoteInput:
    def test_requires_client_id_and_title(self):
        with pytest.raises(ValidationError):
            CreateQuoteInput()

    def test_minimal_input(self):
        inp = CreateQuoteInput(client_id="Z2lkOi8vSm9iYmVyL0NsaWVudC8x", title="HVAC replacement estimate")
        assert inp.title == "HVAC replacement estimate"
        assert inp.message is None

    def test_with_message(self):
        inp = CreateQuoteInput(
            client_id="Z2lkOi8vSm9iYmVyL0NsaWVudC8x",
            title="HVAC replacement estimate",
            message="Includes labor + parts + 1-year warranty.",
        )
        assert "warranty" in inp.message
