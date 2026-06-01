import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import httpx

from .logging_config import configure_logging


TESTNET_BASE_URL = "https://testnet.binancefuture.com"


class BinanceClientError(RuntimeError):
    """Base exception for Binance client failures."""


class BinanceAPIError(BinanceClientError):
    """Raised when Binance returns a non-success HTTP response."""


class BinanceRequestError(BinanceClientError):
    """Raised when a request cannot be completed."""


class BinanceFuturesClient:
    """HTTP client for signed Binance Futures testnet requests."""

    def __init__(
        self,
        api_key: str,
        api_secret: str,
        base_url: str = TESTNET_BASE_URL,
        timeout: float = 10.0,
        recv_window: int = 5000,
    ) -> None:
        if not api_key:
            raise ValueError("API_KEY is required")
        if not api_secret:
            raise ValueError("API_SECRET is required")

        self.api_key = api_key
        self.api_secret = api_secret.encode("utf-8")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.recv_window = recv_window
        self.logger = configure_logging()

    def request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        signed: bool = True,
    ) -> dict[str, Any]:
        """Send an HTTP request and return the raw JSON response."""
        request_params = dict(params or {})

        if signed:
            request_params["timestamp"] = int(time.time() * 1000)
            request_params["recvWindow"] = self.recv_window
            request_params["signature"] = self._sign(request_params)

        url = f"{self.base_url}{path}"
        headers = {"X-MBX-APIKEY": self.api_key}
        query = self._redact_signature(request_params)

        self.logger.info("request method=%s url=%s params=%s", method, url, query)

        try:
            with httpx.Client(timeout=self.timeout) as http_client:
                response = http_client.request(
                    method=method.upper(),
                    url=url,
                    params=request_params,
                    headers=headers,
                )
        except httpx.TimeoutException as exc:
            self.logger.error("request_timeout method=%s url=%s error=%s", method, url, exc)
            raise BinanceRequestError("Network timeout while contacting Binance") from exc
        except httpx.RequestError as exc:
            self.logger.error("request_error method=%s url=%s error=%s", method, url, exc)
            raise BinanceRequestError(f"Network error while contacting Binance: {exc}") from exc

        response_body = self._response_json(response)
        self.logger.info(
            "response status_code=%s body=%s",
            response.status_code,
            response_body,
        )

        if response.status_code >= 400:
            message = self._error_message(response_body)
            raise BinanceAPIError(f"Binance API error {response.status_code}: {message}")

        return response_body

    def _sign(self, params: dict[str, Any]) -> str:
        query_string = urlencode(params, doseq=True)
        return hmac.new(
            self.api_secret,
            query_string.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    @staticmethod
    def _response_json(response: httpx.Response) -> dict[str, Any]:
        try:
            payload = response.json()
        except ValueError:
            return {"raw": response.text}

        if isinstance(payload, dict):
            return payload

        return {"data": payload}

    @staticmethod
    def _error_message(payload: dict[str, Any]) -> str:
        message = payload.get("msg") or payload.get("message") or payload.get("raw")
        return str(message or payload)

    @staticmethod
    def _redact_signature(params: dict[str, Any]) -> dict[str, Any]:
        redacted = dict(params)
        if "signature" in redacted:
            redacted["signature"] = "***"
        return redacted
