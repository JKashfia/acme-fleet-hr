"""Request and response bodies for login (SRS-AUTH-01, SRS-AUTH-02)."""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

Role = Literal["fleet_manager", "hr_officer", "driver"]


class LoginRequest(BaseModel):
    model_config = ConfigDict(
        json_schema_extra={"examples": [{"username": "rafiq.manager", "password": "********"}]}
    )

    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class LoginResponse(BaseModel):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.signature",
        "token_type": "bearer",
        "expires_in": 43200,
        "role": "fleet_manager",
        "company_id": 1,
    }]})

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Seconds until the token expires")
    role: Role
    company_id: int


class DriverLoginResponse(LoginResponse):
    model_config = ConfigDict(json_schema_extra={"examples": [{
        "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.signature",
        "token_type": "bearer",
        "expires_in": 43200,
        "role": "driver",
        "company_id": 1,
        "driver_id": 7,
        "language": "bn",
    }]})

    driver_id: int
    language: Literal["en", "bn"]
