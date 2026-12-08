import asyncio
import os
import json
import requests
from requests.exceptions import RequestException
from urllib.parse import urlencode
from logger import Logger

class HTTPClient:
    def __init__(self):
        self.logger = Logger()

    async def process_request(self, message_body):
        # Extract request details
        service_name = message_body["serviceDetails"]["serviceName"]
        http_request = message_body["httpRequest"]
        method = http_request["method"]
        path = http_request["path"]
        port = http_request["port"]

        query_params = http_request.get("queryParams", {})
        headers = http_request.get("headers", {})
        body = http_request.get("body", None)
        timeout = http_request.get("timeout", 7000) / 1000  # Convert from ms to seconds

        # Handle retry policy
        retry_policy = http_request.get("retryPolicy", {
            "maxRetries": 0,
            "retryInterval": 1000,
            "retryStatusCodes": []
        })
        max_retries = retry_policy.get("maxRetries", 0)
        retry_interval = retry_policy.get("retryInterval", 1000)
        retry_status_codes = retry_policy.get("retryStatusCodes", [])

        self.logger.info(f"Processing HTTP request for service: {service_name}")
        self.logger.debug(f"HTTP request details: {method} {path} port:{port}")
        self.logger.debug(f"Query params: {query_params}")
        self.logger.debug(f"Headers: {headers}")
        self.logger.debug(f"Body: {body}")
        self.logger.debug(f"Timeout: {timeout}s")
        self.logger.debug(f"Retry policy: max_retries={max_retries}, interval={retry_interval}ms, status_codes={retry_status_codes}")

        # Prepare the URL
        domain = os.environ.get("CLIENT_CONTAINER_NAME")
        base_url = f"http://{domain}:{port}"
        url = f"{base_url}{path}"
        if query_params:
            url = f"{url}?{urlencode(query_params)}"

        self.logger.info(f"Making request to URL: {url}")
        
        return await self._send_request(
            method=method,
            url=url,
            headers=headers,
            body=body,
            timeout=timeout,
            max_retries=max_retries,
            retry_interval=retry_interval,
            retry_status_codes=retry_status_codes
        )

    async def _send_request(self, method, url, headers, body, timeout, 
                           max_retries, retry_interval, retry_status_codes):
        current_retry = 0
        
        while True:
            try:
                if method == "POST":
                    self.logger.info("Performing HTTP POST request")
                    response = requests.post(url, headers=headers, json=body, timeout=timeout)
                elif method == "GET":
                    self.logger.info("Performing HTTP GET request")
                    response = requests.get(url, headers=headers, timeout=timeout)
                elif method == "PUT":
                    self.logger.info("Performing HTTP PUT request")
                    response = requests.put(url, headers=headers, json=body, timeout=timeout)
                elif method == "DELETE":
                    self.logger.info("Performing HTTP DELETE request")
                    response = requests.delete(url, headers=headers, timeout=timeout)
                else:
                    self.logger.error(f"Unsupported HTTP method: {method}")
                    return {
                        "success": False,
                        "error": f"Unsupported HTTP method: {method}"
                    }

                self.logger.info(f"Received response with status code: {response.status_code}")
                
                # Check if we need to retry
                if response.status_code in retry_status_codes and current_retry < max_retries:
                    current_retry += 1
                    self.logger.warning(f"Received status code {response.status_code}, retrying ({current_retry}/{max_retries})...")
                    await asyncio.sleep(retry_interval / 1000)  # Convert from ms to seconds
                    continue

                # Process the response
                try:
                    json_response = response.json()
                    self.logger.debug("Response received as JSON")
                    return {
                        "success": response.status_code < 400,
                        "statusCode": response.status_code,
                        "headers": dict(response.headers),
                        "body": json_response
                    }
                except ValueError:
                    # Response is not JSON
                    self.logger.debug("Response received as text (not JSON)")
                    return {
                        "success": response.status_code < 400,
                        "statusCode": response.status_code,
                        "headers": dict(response.headers),
                        "body": response.text
                    }

            except RequestException as e:
                self.logger.error(f"Request error: {e}")
                if current_retry < max_retries:
                    current_retry += 1
                    self.logger.warning(f"Network error, retrying ({current_retry}/{max_retries})...")
                    await asyncio.sleep(retry_interval / 1000)
                else:
                    self.logger.error("Max retries reached, giving up")
                    return {
                        "success": False,
                        "error": str(e)
                    }