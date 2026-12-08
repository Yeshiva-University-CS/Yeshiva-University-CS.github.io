from enum import Enum
from typing import Any, Dict, Optional
from fastapi import FastAPI
from pydantic import BaseModel


class ServiceDetails(BaseModel):
    serviceName: str

class RetryPolicy(BaseModel):
    maxRetries: int
    retryInterval: int
    retryStatusCodes: list

class Method(str, Enum):
    GET = "GET"
    POST = "POST"
    PUT = "PUT"
    DELETE = "DELETE"
    PATCH = "PATCH"
    OPTIONS = "OPTIONS"
    HEAD = "HEAD"


class HttpRequest(BaseModel):
    method: Method
    path: str
    port: int
    queryParams: Optional[Dict[str, str]] = None  # Use Dict instead of dict
    headers: Optional[Dict[str, str]] = None  # Headers are typically str:str
    body: Optional[Dict[str, str]] = None  # Body can be any JSON serializable object
    timeout: Optional[int] = 5000
    retryPolicy: Optional[RetryPolicy] = None

class ClientRequest(BaseModel):
    serviceDetails: ServiceDetails
    httpRequest: HttpRequest

'''
Example of ClientRequest

{
    "serviceDetails": {"serviceName": "user-service"},
    "httpRequest": {
        "method": "POST",
        "path": "/api/users",
        "port": 8080,
        "queryParams": {"version": "1.0", "debug": "true"},
        "headers": {
            "Content-Type": "application/json",
            "Authorization": "Bearer token123",
            "X-Request-ID": "req-123-456-789",
        },
        "body": {"name": "John Doe", "email": "john.doe@example.com", "role": "admin"},
        "timeout": 10000,
        "retryPolicy": {
            "maxRetries": 3,
            "retryInterval": 1000,
            "retryStatusCodes": [408, 429, 500, 502, 503, 504],
        },
    },
}


'''
