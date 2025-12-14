"""
Tests for HTTP Client and Retry Utilities.

外部API共通クライアントとリトライ・タイムアウト処理のテスト。
"""

import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.exceptions import ExternalAPIError
from app.utils.http_client import HttpClient, http_get, http_post
from app.utils.retry import (
    CircuitBreaker,
    RetryConfig,
    TimeoutConfig,
    execute_with_timeout,
    retry,
    retry_with_timeout,
    with_retry,
    with_timeout,
)


class TestHttpClient:
    """Tests for HttpClient class."""

    @pytest.mark.asyncio
    async def test_client_must_be_used_as_context_manager(self) -> None:
        """HttpClientはコンテキストマネージャーとして使用する必要がある."""
        client = HttpClient()
        with pytest.raises(RuntimeError, match="must be used as an async context manager"):
            await client.get("https://example.com")

    @pytest.mark.asyncio
    async def test_get_success(self) -> None:
        """GETリクエスト成功時にJSONデータを返す."""
        mock_response = MagicMock()
        mock_response.content = b'{"key": "value"}'
        mock_response.json.return_value = {"key": "value"}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response

            async with HttpClient() as client:
                result = await client.get("https://api.example.com/data")

            assert result == {"key": "value"}
            mock_request.assert_called_once()

    @pytest.mark.asyncio
    async def test_get_timeout_error(self) -> None:
        """GETリクエストがタイムアウトした場合にExternalAPIErrorを発生させる."""
        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.TimeoutException("Timeout")

            async with HttpClient() as client:
                with pytest.raises(ExternalAPIError) as exc_info:
                    await client.get("https://api.example.com/data", service_name="TestAPI")

            assert "タイムアウト" in exc_info.value.message
            assert exc_info.value.status_code == 502

    @pytest.mark.asyncio
    async def test_get_http_error(self) -> None:
        """HTTPエラー時にExternalAPIErrorを発生させる."""
        mock_response = MagicMock()
        mock_response.status_code = 500

        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.side_effect = httpx.HTTPStatusError(
                "Server Error",
                request=MagicMock(),
                response=mock_response,
            )

            async with HttpClient() as client:
                with pytest.raises(ExternalAPIError) as exc_info:
                    await client.get("https://api.example.com/data", service_name="TestAPI")

            assert "500" in exc_info.value.message

    @pytest.mark.asyncio
    async def test_post_success(self) -> None:
        """POSTリクエスト成功時にJSONデータを返す."""
        mock_response = MagicMock()
        mock_response.content = b'{"id": 1}'
        mock_response.json.return_value = {"id": 1}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response

            async with HttpClient() as client:
                result = await client.post(
                    "https://api.example.com/users",
                    json={"name": "Test"},
                )

            assert result == {"id": 1}

    @pytest.mark.asyncio
    async def test_empty_response(self) -> None:
        """空のレスポンスを処理できる."""
        mock_response = MagicMock()
        mock_response.content = b""
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response

            async with HttpClient() as client:
                result = await client.get("https://api.example.com/empty")

            assert result == {}

    @pytest.mark.asyncio
    async def test_get_raw_success(self) -> None:
        """get_rawがhttpx.Responseを返す."""
        mock_response = MagicMock(spec=httpx.Response)
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.get", new_callable=AsyncMock) as mock_get:
            mock_get.return_value = mock_response

            async with HttpClient() as client:
                result = await client.get_raw("https://example.com/page.html")

            assert result == mock_response


class TestConvenienceFunctions:
    """Tests for convenience functions."""

    @pytest.mark.asyncio
    async def test_http_get(self) -> None:
        """http_get関数が正常に動作する."""
        mock_response = MagicMock()
        mock_response.content = b'{"data": "test"}'
        mock_response.json.return_value = {"data": "test"}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response

            result = await http_get("https://api.example.com/data")

            assert result == {"data": "test"}

    @pytest.mark.asyncio
    async def test_http_post(self) -> None:
        """http_post関数が正常に動作する."""
        mock_response = MagicMock()
        mock_response.content = b'{"success": true}'
        mock_response.json.return_value = {"success": True}
        mock_response.raise_for_status = MagicMock()

        with patch("httpx.AsyncClient.request", new_callable=AsyncMock) as mock_request:
            mock_request.return_value = mock_response

            result = await http_post(
                "https://api.example.com/submit",
                json={"key": "value"},
            )

            assert result == {"success": True}


class TestRetryConfig:
    """Tests for RetryConfig class."""

    def test_default_config(self) -> None:
        """デフォルト設定が正しい."""
        config = RetryConfig()
        assert config.max_attempts == 3
        assert config.base_delay == 1.0
        assert config.max_delay == 30.0
        assert config.jitter is True

    def test_calculate_delay_exponential(self) -> None:
        """指数バックオフで遅延が計算される."""
        config = RetryConfig(base_delay=1.0, exponential_base=2.0, jitter=False)

        assert config.calculate_delay(0) == 1.0  # 1 * 2^0
        assert config.calculate_delay(1) == 2.0  # 1 * 2^1
        assert config.calculate_delay(2) == 4.0  # 1 * 2^2

    def test_calculate_delay_max_limit(self) -> None:
        """遅延が最大値を超えない."""
        config = RetryConfig(base_delay=1.0, max_delay=5.0, jitter=False)

        assert config.calculate_delay(10) == 5.0

    def test_calculate_delay_with_jitter(self) -> None:
        """ジッターが遅延に影響を与える."""
        config = RetryConfig(base_delay=10.0, jitter=True)

        delays = [config.calculate_delay(0) for _ in range(100)]
        # ジッターにより値がばらつく
        assert len(set(delays)) > 1
        # ±25%の範囲内
        assert all(7.5 <= d <= 12.5 for d in delays)


class TestRetryDecorator:
    """Tests for retry decorator."""

    @pytest.mark.asyncio
    async def test_retry_success_first_attempt(self) -> None:
        """最初の試行で成功した場合はリトライしない."""
        call_count = 0

        @retry(RetryConfig(max_attempts=3))
        async def success_func() -> str:
            nonlocal call_count
            call_count += 1
            return "success"

        result = await success_func()

        assert result == "success"
        assert call_count == 1

    @pytest.mark.asyncio
    async def test_retry_success_after_failures(self) -> None:
        """失敗後にリトライして成功する."""
        call_count = 0

        @retry(RetryConfig(max_attempts=3, base_delay=0.01))
        async def flaky_func() -> str:
            nonlocal call_count
            call_count += 1
            if call_count < 3:
                raise ExternalAPIError(service="Test", message="Temporary failure")
            return "success"

        result = await flaky_func()

        assert result == "success"
        assert call_count == 3

    @pytest.mark.asyncio
    async def test_retry_all_attempts_fail(self) -> None:
        """全ての試行が失敗した場合に例外を発生させる."""
        call_count = 0

        @retry(RetryConfig(max_attempts=3, base_delay=0.01))
        async def always_fail() -> str:
            nonlocal call_count
            call_count += 1
            raise ExternalAPIError(service="Test", message="Always fails")

        with pytest.raises(ExternalAPIError):
            await always_fail()

        assert call_count == 3


class TestWithRetry:
    """Tests for with_retry function."""

    @pytest.mark.asyncio
    async def test_with_retry_success(self) -> None:
        """with_retryが正常に動作する."""

        async def success_func(value: int) -> int:
            return value * 2

        result = await with_retry(
            success_func,
            5,
            config=RetryConfig(max_attempts=3),
        )

        assert result == 10


class TestTimeoutDecorator:
    """Tests for timeout decorator."""

    @pytest.mark.asyncio
    async def test_timeout_success(self) -> None:
        """タイムアウト内に完了した場合は成功."""

        @with_timeout(1.0)
        async def fast_func() -> str:
            await asyncio.sleep(0.01)
            return "done"

        result = await fast_func()
        assert result == "done"

    @pytest.mark.asyncio
    async def test_timeout_exceeded(self) -> None:
        """タイムアウトを超えた場合にExternalAPIErrorを発生させる."""

        @with_timeout(0.01, service_name="SlowAPI")
        async def slow_func() -> str:
            await asyncio.sleep(1.0)
            return "done"

        with pytest.raises(ExternalAPIError) as exc_info:
            await slow_func()

        assert "タイムアウト" in exc_info.value.message


class TestExecuteWithTimeout:
    """Tests for execute_with_timeout function."""

    @pytest.mark.asyncio
    async def test_execute_with_timeout_success(self) -> None:
        """execute_with_timeoutが正常に動作する."""

        async def fast_func(value: str) -> str:
            return f"processed: {value}"

        result = await execute_with_timeout(
            fast_func,
            "test",
            timeout=1.0,
        )

        assert result == "processed: test"


class TestRetryWithTimeout:
    """Tests for retry_with_timeout decorator."""

    @pytest.mark.asyncio
    async def test_retry_with_timeout_success(self) -> None:
        """retry_with_timeoutが正常に動作する."""

        @retry_with_timeout(
            retry_config=RetryConfig(max_attempts=2, base_delay=0.01),
            timeout_config=1.0,
        )
        async def func() -> str:
            return "success"

        result = await func()
        assert result == "success"


class TestCircuitBreaker:
    """Tests for CircuitBreaker class."""

    @pytest.mark.asyncio
    async def test_circuit_breaker_closed_state(self) -> None:
        """CLOSED状態ではリクエストが通過する."""
        cb = CircuitBreaker(failure_threshold=3)

        async def success_func() -> str:
            return "success"

        result = await cb.call(success_func)
        assert result == "success"
        assert cb.is_closed

    @pytest.mark.asyncio
    async def test_circuit_breaker_opens_after_failures(self) -> None:
        """失敗がしきい値に達するとOPEN状態になる."""
        cb = CircuitBreaker(failure_threshold=3, service_name="TestAPI")

        async def fail_func() -> str:
            raise ExternalAPIError(service="Test", message="Failure")

        # 3回失敗
        for _ in range(3):
            with pytest.raises(ExternalAPIError):
                await cb.call(fail_func)

        assert cb.is_open

        # OPEN状態ではリクエストが即座に失敗
        with pytest.raises(ExternalAPIError) as exc_info:
            await cb.call(fail_func)

        assert "サーキットブレーカー作動中" in exc_info.value.message

    @pytest.mark.asyncio
    async def test_circuit_breaker_recovery(self) -> None:
        """リカバリータイムアウト後にHALF_OPEN状態に遷移する."""
        cb = CircuitBreaker(failure_threshold=2, recovery_timeout=0.01)

        async def fail_func() -> str:
            raise ExternalAPIError(service="Test", message="Failure")

        async def success_func() -> str:
            return "success"

        # 2回失敗してOPEN状態に
        for _ in range(2):
            with pytest.raises(ExternalAPIError):
                await cb.call(fail_func)

        assert cb.is_open

        # リカバリータイムアウト待機
        await asyncio.sleep(0.02)

        # 成功するとCLOSED状態に戻る
        result = await cb.call(success_func)
        assert result == "success"
        assert cb.is_closed


class TestTimeoutConfig:
    """Tests for TimeoutConfig class."""

    def test_default_config(self) -> None:
        """デフォルト設定が正しい."""
        config = TimeoutConfig()
        assert config.connect_timeout == 10.0
        assert config.read_timeout == 30.0
        assert config.total_timeout == 40.0

    def test_custom_total_timeout(self) -> None:
        """カスタムtotal_timeoutが設定できる."""
        config = TimeoutConfig(total_timeout=60.0)
        assert config.total_timeout == 60.0
