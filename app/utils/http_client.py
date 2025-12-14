"""
HTTP Client for External API Communication.

外部APIとの通信を行う共通HTTPクライアントを提供する。
"""

import logging
from typing import Any, Dict, Optional

import httpx

from app.config import settings
from app.exceptions import ExternalAPIError

logger = logging.getLogger(__name__)


class HttpClient:
    """
    Async HTTP client for external API communication.

    Provides a unified interface for making HTTP requests to external services
    with built-in error handling and logging.

    Attributes:
        base_url: Base URL for API requests.
        timeout: Request timeout in seconds.
        headers: Default headers for all requests.

    Example:
        ```python
        async with HttpClient(base_url="https://api.example.com") as client:
            response = await client.get("/users/1")
            print(response)
        ```
    """

    DEFAULT_TIMEOUT = 30.0
    DEFAULT_HEADERS = {
        "Accept": "application/json",
        "User-Agent": f"{settings.APP_NAME}/1.0",
    }

    def __init__(
        self,
        base_url: Optional[str] = None,
        timeout: float = DEFAULT_TIMEOUT,
        headers: Optional[Dict[str, str]] = None,
    ) -> None:
        """
        Initialize HTTP client.

        Args:
            base_url: Base URL for API requests. Defaults to None.
            timeout: Request timeout in seconds. Defaults to 30.0.
            headers: Additional headers to include in requests. Defaults to None.
        """
        self.base_url = base_url
        self.timeout = timeout
        self.headers = {**self.DEFAULT_HEADERS, **(headers or {})}
        self._client: Optional[httpx.AsyncClient] = None

    async def __aenter__(self) -> "HttpClient":
        """Enter async context manager."""
        self._client = httpx.AsyncClient(
            base_url=self.base_url or "",
            timeout=httpx.Timeout(self.timeout),
            headers=self.headers,
            follow_redirects=True,
        )
        return self

    async def __aexit__(self, exc_type: Any, exc_val: Any, exc_tb: Any) -> None:
        """Exit async context manager."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def _get_client(self) -> httpx.AsyncClient:
        """
        Get the HTTP client instance.

        Returns:
            httpx.AsyncClient: The HTTP client instance.

        Raises:
            RuntimeError: If client is not initialized.
        """
        if self._client is None:
            raise RuntimeError(
                "HttpClient must be used as an async context manager. "
                "Use 'async with HttpClient() as client:'"
            )
        return self._client

    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        service_name: str = "外部API",
    ) -> Dict[str, Any]:
        """
        Make GET request.

        Args:
            url: Request URL (relative to base_url or absolute).
            params: Query parameters. Defaults to None.
            headers: Additional headers. Defaults to None.
            service_name: Service name for error messages. Defaults to "外部API".

        Returns:
            Dict[str, Any]: Response JSON data.

        Raises:
            ExternalAPIError: If request fails.
        """
        return await self._request(
            method="GET",
            url=url,
            params=params,
            headers=headers,
            service_name=service_name,
        )

    async def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        service_name: str = "外部API",
    ) -> Dict[str, Any]:
        """
        Make POST request.

        Args:
            url: Request URL (relative to base_url or absolute).
            data: Form data. Defaults to None.
            json: JSON data. Defaults to None.
            params: Query parameters. Defaults to None.
            headers: Additional headers. Defaults to None.
            service_name: Service name for error messages. Defaults to "外部API".

        Returns:
            Dict[str, Any]: Response JSON data.

        Raises:
            ExternalAPIError: If request fails.
        """
        return await self._request(
            method="POST",
            url=url,
            data=data,
            json=json,
            params=params,
            headers=headers,
            service_name=service_name,
        )

    async def put(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        service_name: str = "外部API",
    ) -> Dict[str, Any]:
        """
        Make PUT request.

        Args:
            url: Request URL (relative to base_url or absolute).
            data: Form data. Defaults to None.
            json: JSON data. Defaults to None.
            params: Query parameters. Defaults to None.
            headers: Additional headers. Defaults to None.
            service_name: Service name for error messages. Defaults to "外部API".

        Returns:
            Dict[str, Any]: Response JSON data.

        Raises:
            ExternalAPIError: If request fails.
        """
        return await self._request(
            method="PUT",
            url=url,
            data=data,
            json=json,
            params=params,
            headers=headers,
            service_name=service_name,
        )

    async def delete(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        service_name: str = "外部API",
    ) -> Dict[str, Any]:
        """
        Make DELETE request.

        Args:
            url: Request URL (relative to base_url or absolute).
            params: Query parameters. Defaults to None.
            headers: Additional headers. Defaults to None.
            service_name: Service name for error messages. Defaults to "外部API".

        Returns:
            Dict[str, Any]: Response JSON data.

        Raises:
            ExternalAPIError: If request fails.
        """
        return await self._request(
            method="DELETE",
            url=url,
            params=params,
            headers=headers,
            service_name=service_name,
        )

    async def get_raw(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        service_name: str = "外部API",
    ) -> httpx.Response:
        """
        Make GET request and return raw response.

        Useful for non-JSON responses (HTML, binary, etc.).

        Args:
            url: Request URL (relative to base_url or absolute).
            params: Query parameters. Defaults to None.
            headers: Additional headers. Defaults to None.
            service_name: Service name for error messages. Defaults to "外部API".

        Returns:
            httpx.Response: Raw HTTP response.

        Raises:
            ExternalAPIError: If request fails.
        """
        client = self._get_client()
        request_headers = {**self.headers, **(headers or {})}

        try:
            logger.debug(f"GET (raw) {url}")
            response = await client.get(url, params=params, headers=request_headers)
            response.raise_for_status()
            return response

        except httpx.TimeoutException as e:
            logger.error(f"Request timeout for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}への接続がタイムアウトしました",
            )
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code} for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}からエラーレスポンスを受信しました（ステータス: {e.response.status_code}）",
            )
        except httpx.RequestError as e:
            logger.error(f"Request error for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}との通信に失敗しました",
            )

    async def _request(
        self,
        method: str,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        json: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        service_name: str = "外部API",
    ) -> Dict[str, Any]:
        """
        Make HTTP request.

        Args:
            method: HTTP method (GET, POST, PUT, DELETE).
            url: Request URL.
            data: Form data. Defaults to None.
            json: JSON data. Defaults to None.
            params: Query parameters. Defaults to None.
            headers: Additional headers. Defaults to None.
            service_name: Service name for error messages. Defaults to "外部API".

        Returns:
            Dict[str, Any]: Response JSON data.

        Raises:
            ExternalAPIError: If request fails.
        """
        client = self._get_client()
        request_headers = {**self.headers, **(headers or {})}

        try:
            logger.debug(f"{method} {url}")
            response = await client.request(
                method=method,
                url=url,
                params=params,
                data=data,
                json=json,
                headers=request_headers,
            )
            response.raise_for_status()

            # Handle empty response
            if not response.content:
                return {}

            return response.json()

        except httpx.TimeoutException as e:
            logger.error(f"Request timeout for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}への接続がタイムアウトしました",
            )
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error {e.response.status_code} for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}からエラーレスポンスを受信しました（ステータス: {e.response.status_code}）",
            )
        except httpx.RequestError as e:
            logger.error(f"Request error for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}との通信に失敗しました",
            )
        except ValueError as e:
            logger.error(f"JSON decode error for {url}: {e}")
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}からの応答を解析できませんでした",
            )


# Convenience function for one-off requests
async def http_get(
    url: str,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = HttpClient.DEFAULT_TIMEOUT,
    service_name: str = "外部API",
) -> Dict[str, Any]:
    """
    Make a simple GET request.

    Convenience function for one-off requests without creating a client instance.

    Args:
        url: Request URL.
        params: Query parameters. Defaults to None.
        headers: Additional headers. Defaults to None.
        timeout: Request timeout in seconds. Defaults to 30.0.
        service_name: Service name for error messages. Defaults to "外部API".

    Returns:
        Dict[str, Any]: Response JSON data.

    Raises:
        ExternalAPIError: If request fails.

    Example:
        ```python
        data = await http_get("https://api.example.com/users/1")
        ```
    """
    async with HttpClient(timeout=timeout, headers=headers) as client:
        return await client.get(url, params=params, service_name=service_name)


async def http_post(
    url: str,
    data: Optional[Dict[str, Any]] = None,
    json: Optional[Dict[str, Any]] = None,
    params: Optional[Dict[str, Any]] = None,
    headers: Optional[Dict[str, str]] = None,
    timeout: float = HttpClient.DEFAULT_TIMEOUT,
    service_name: str = "外部API",
) -> Dict[str, Any]:
    """
    Make a simple POST request.

    Convenience function for one-off requests without creating a client instance.

    Args:
        url: Request URL.
        data: Form data. Defaults to None.
        json: JSON data. Defaults to None.
        params: Query parameters. Defaults to None.
        headers: Additional headers. Defaults to None.
        timeout: Request timeout in seconds. Defaults to 30.0.
        service_name: Service name for error messages. Defaults to "外部API".

    Returns:
        Dict[str, Any]: Response JSON data.

    Raises:
        ExternalAPIError: If request fails.

    Example:
        ```python
        data = await http_post("https://api.example.com/users", json={"name": "John"})
        ```
    """
    async with HttpClient(timeout=timeout, headers=headers) as client:
        return await client.post(
            url, data=data, json=json, params=params, service_name=service_name
        )
