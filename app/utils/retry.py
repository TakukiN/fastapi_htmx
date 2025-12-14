"""
Retry and Timeout Utilities for External API Communication.

外部API通信のためのリトライ・タイムアウト処理を提供する。
"""

import asyncio
import functools
import logging
import random
from typing import Any, Callable, Optional, Tuple, Type, TypeVar, Union

from app.exceptions import ExternalAPIError

logger = logging.getLogger(__name__)

T = TypeVar("T")


class RetryConfig:
    """
    Configuration for retry behavior.

    Attributes:
        max_attempts: Maximum number of retry attempts.
        base_delay: Base delay between retries in seconds.
        max_delay: Maximum delay between retries in seconds.
        exponential_base: Base for exponential backoff calculation.
        jitter: Whether to add random jitter to delays.
        retryable_exceptions: Tuple of exception types that should trigger a retry.
    """

    def __init__(
        self,
        max_attempts: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None,
    ) -> None:
        """
        Initialize retry configuration.

        Args:
            max_attempts: Maximum number of retry attempts. Defaults to 3.
            base_delay: Base delay between retries in seconds. Defaults to 1.0.
            max_delay: Maximum delay between retries in seconds. Defaults to 30.0.
            exponential_base: Base for exponential backoff. Defaults to 2.0.
            jitter: Whether to add random jitter. Defaults to True.
            retryable_exceptions: Exceptions that trigger retry. Defaults to common exceptions.
        """
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions or (
            ExternalAPIError,
            ConnectionError,
            TimeoutError,
            asyncio.TimeoutError,
        )

    def calculate_delay(self, attempt: int) -> float:
        """
        Calculate delay for a given attempt using exponential backoff.

        Args:
            attempt: Current attempt number (0-indexed).

        Returns:
            float: Delay in seconds.
        """
        delay = min(
            self.base_delay * (self.exponential_base ** attempt),
            self.max_delay,
        )

        if self.jitter:
            # Add random jitter (±25% of delay)
            jitter_range = delay * 0.25
            delay += random.uniform(-jitter_range, jitter_range)

        return max(0, delay)


# Default retry configuration
DEFAULT_RETRY_CONFIG = RetryConfig()


def retry(
    config: Optional[RetryConfig] = None,
    service_name: str = "外部API",
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator for adding retry logic to async functions.

    Args:
        config: Retry configuration. Defaults to DEFAULT_RETRY_CONFIG.
        service_name: Service name for error messages. Defaults to "外部API".

    Returns:
        Callable: Decorated function with retry logic.

    Example:
        ```python
        @retry(RetryConfig(max_attempts=5))
        async def fetch_data():
            return await api.get("/data")
        ```
    """
    retry_config = config or DEFAULT_RETRY_CONFIG

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            last_exception: Optional[Exception] = None

            for attempt in range(retry_config.max_attempts):
                try:
                    return await func(*args, **kwargs)

                except retry_config.retryable_exceptions as e:
                    last_exception = e
                    remaining_attempts = retry_config.max_attempts - attempt - 1

                    if remaining_attempts > 0:
                        delay = retry_config.calculate_delay(attempt)
                        logger.warning(
                            f"{service_name}への接続に失敗しました "
                            f"(試行 {attempt + 1}/{retry_config.max_attempts})。"
                            f"{delay:.1f}秒後にリトライします。エラー: {e}"
                        )
                        await asyncio.sleep(delay)
                    else:
                        logger.error(
                            f"{service_name}への接続に失敗しました "
                            f"(最大試行回数 {retry_config.max_attempts} に到達)。"
                            f"エラー: {e}"
                        )

            # All retries exhausted
            if isinstance(last_exception, ExternalAPIError):
                raise last_exception
            raise ExternalAPIError(
                service=service_name,
                message=f"{service_name}への接続に失敗しました（リトライ回数上限に到達）",
            )

        return wrapper

    return decorator


async def with_retry(
    func: Callable[..., T],
    *args: Any,
    config: Optional[RetryConfig] = None,
    service_name: str = "外部API",
    **kwargs: Any,
) -> T:
    """
    Execute an async function with retry logic.

    Alternative to using the @retry decorator for one-off calls.

    Args:
        func: Async function to execute.
        *args: Positional arguments for the function.
        config: Retry configuration. Defaults to DEFAULT_RETRY_CONFIG.
        service_name: Service name for error messages. Defaults to "外部API".
        **kwargs: Keyword arguments for the function.

    Returns:
        T: Function result.

    Raises:
        ExternalAPIError: If all retry attempts fail.

    Example:
        ```python
        result = await with_retry(
            api.get,
            "/users/1",
            config=RetryConfig(max_attempts=5),
            service_name="UserAPI",
        )
        ```
    """
    retry_config = config or DEFAULT_RETRY_CONFIG

    @retry(config=retry_config, service_name=service_name)
    async def _wrapped() -> T:
        return await func(*args, **kwargs)

    return await _wrapped()


class TimeoutConfig:
    """
    Configuration for timeout behavior.

    Attributes:
        connect_timeout: Timeout for establishing connection in seconds.
        read_timeout: Timeout for reading response in seconds.
        total_timeout: Total timeout for the entire operation in seconds.
    """

    def __init__(
        self,
        connect_timeout: float = 10.0,
        read_timeout: float = 30.0,
        total_timeout: Optional[float] = None,
    ) -> None:
        """
        Initialize timeout configuration.

        Args:
            connect_timeout: Connection timeout in seconds. Defaults to 10.0.
            read_timeout: Read timeout in seconds. Defaults to 30.0.
            total_timeout: Total operation timeout. Defaults to connect + read.
        """
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.total_timeout = total_timeout or (connect_timeout + read_timeout)


# Default timeout configuration
DEFAULT_TIMEOUT_CONFIG = TimeoutConfig()


def with_timeout(
    timeout: Optional[Union[float, TimeoutConfig]] = None,
    service_name: str = "外部API",
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator for adding timeout to async functions.

    Args:
        timeout: Timeout in seconds or TimeoutConfig. Defaults to DEFAULT_TIMEOUT_CONFIG.
        service_name: Service name for error messages. Defaults to "外部API".

    Returns:
        Callable: Decorated function with timeout.

    Example:
        ```python
        @with_timeout(30.0)
        async def slow_operation():
            return await api.get("/slow-endpoint")
        ```
    """
    if timeout is None:
        timeout_seconds = DEFAULT_TIMEOUT_CONFIG.total_timeout
    elif isinstance(timeout, TimeoutConfig):
        timeout_seconds = timeout.total_timeout
    else:
        timeout_seconds = timeout

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> T:
            try:
                return await asyncio.wait_for(
                    func(*args, **kwargs),
                    timeout=timeout_seconds,
                )
            except asyncio.TimeoutError:
                logger.error(
                    f"{service_name}への接続がタイムアウトしました "
                    f"({timeout_seconds}秒)"
                )
                raise ExternalAPIError(
                    service=service_name,
                    message=f"{service_name}への接続がタイムアウトしました",
                )

        return wrapper

    return decorator


async def execute_with_timeout(
    func: Callable[..., T],
    *args: Any,
    timeout: Optional[Union[float, TimeoutConfig]] = None,
    service_name: str = "外部API",
    **kwargs: Any,
) -> T:
    """
    Execute an async function with timeout.

    Alternative to using the @with_timeout decorator for one-off calls.

    Args:
        func: Async function to execute.
        *args: Positional arguments for the function.
        timeout: Timeout in seconds or TimeoutConfig. Defaults to DEFAULT_TIMEOUT_CONFIG.
        service_name: Service name for error messages. Defaults to "外部API".
        **kwargs: Keyword arguments for the function.

    Returns:
        T: Function result.

    Raises:
        ExternalAPIError: If operation times out.

    Example:
        ```python
        result = await execute_with_timeout(
            api.get,
            "/slow-endpoint",
            timeout=60.0,
            service_name="SlowAPI",
        )
        ```
    """
    if timeout is None:
        timeout_seconds = DEFAULT_TIMEOUT_CONFIG.total_timeout
    elif isinstance(timeout, TimeoutConfig):
        timeout_seconds = timeout.total_timeout
    else:
        timeout_seconds = timeout

    try:
        return await asyncio.wait_for(
            func(*args, **kwargs),
            timeout=timeout_seconds,
        )
    except asyncio.TimeoutError:
        logger.error(
            f"{service_name}への接続がタイムアウトしました ({timeout_seconds}秒)"
        )
        raise ExternalAPIError(
            service=service_name,
            message=f"{service_name}への接続がタイムアウトしました",
        )


def retry_with_timeout(
    retry_config: Optional[RetryConfig] = None,
    timeout_config: Optional[Union[float, TimeoutConfig]] = None,
    service_name: str = "外部API",
) -> Callable[[Callable[..., T]], Callable[..., T]]:
    """
    Decorator combining retry and timeout functionality.

    Args:
        retry_config: Retry configuration. Defaults to DEFAULT_RETRY_CONFIG.
        timeout_config: Timeout configuration. Defaults to DEFAULT_TIMEOUT_CONFIG.
        service_name: Service name for error messages. Defaults to "外部API".

    Returns:
        Callable: Decorated function with retry and timeout.

    Example:
        ```python
        @retry_with_timeout(
            retry_config=RetryConfig(max_attempts=3),
            timeout_config=TimeoutConfig(total_timeout=30.0),
        )
        async def fetch_data():
            return await api.get("/data")
        ```
    """

    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        # Apply timeout first, then retry (so each attempt has its own timeout)
        timed_func = with_timeout(timeout_config, service_name)(func)
        retried_func = retry(retry_config, service_name)(timed_func)
        return retried_func

    return decorator


class CircuitBreaker:
    """
    Circuit breaker pattern implementation for external API calls.

    Prevents cascading failures by stopping requests to a failing service
    after a threshold of failures is reached.

    States:
        - CLOSED: Normal operation, requests pass through.
        - OPEN: Circuit is tripped, requests fail immediately.
        - HALF_OPEN: Testing if service has recovered.

    Attributes:
        failure_threshold: Number of failures before opening circuit.
        recovery_timeout: Seconds to wait before attempting recovery.
        service_name: Name of the service for logging.
    """

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        service_name: str = "外部API",
    ) -> None:
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Failures before opening circuit. Defaults to 5.
            recovery_timeout: Seconds before recovery attempt. Defaults to 60.0.
            service_name: Service name for logging. Defaults to "外部API".
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.service_name = service_name

        self._failures = 0
        self._last_failure_time: Optional[float] = None
        self._state = "CLOSED"
        self._lock = asyncio.Lock()

    @property
    def is_open(self) -> bool:
        """Check if circuit is open."""
        return self._state == "OPEN"

    @property
    def is_closed(self) -> bool:
        """Check if circuit is closed."""
        return self._state == "CLOSED"

    async def _should_allow_request(self) -> bool:
        """Determine if request should be allowed."""
        async with self._lock:
            if self._state == "CLOSED":
                return True

            if self._state == "OPEN":
                # Check if recovery timeout has passed
                if self._last_failure_time is not None:
                    elapsed = asyncio.get_event_loop().time() - self._last_failure_time
                    if elapsed >= self.recovery_timeout:
                        self._state = "HALF_OPEN"
                        logger.info(
                            f"{self.service_name}: サーキットブレーカーがHALF_OPEN状態に遷移"
                        )
                        return True
                return False

            # HALF_OPEN: allow one request to test
            return True

    async def _record_success(self) -> None:
        """Record a successful request."""
        async with self._lock:
            if self._state == "HALF_OPEN":
                self._state = "CLOSED"
                self._failures = 0
                logger.info(
                    f"{self.service_name}: サーキットブレーカーがCLOSED状態に復帰"
                )
            elif self._state == "CLOSED":
                self._failures = 0

    async def _record_failure(self) -> None:
        """Record a failed request."""
        async with self._lock:
            self._failures += 1
            self._last_failure_time = asyncio.get_event_loop().time()

            if self._state == "HALF_OPEN":
                self._state = "OPEN"
                logger.warning(
                    f"{self.service_name}: サーキットブレーカーがOPEN状態に戻りました"
                )
            elif self._failures >= self.failure_threshold:
                self._state = "OPEN"
                logger.warning(
                    f"{self.service_name}: サーキットブレーカーがOPEN状態に遷移 "
                    f"(失敗回数: {self._failures})"
                )

    async def call(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        """
        Execute function with circuit breaker protection.

        Args:
            func: Async function to execute.
            *args: Positional arguments.
            **kwargs: Keyword arguments.

        Returns:
            T: Function result.

        Raises:
            ExternalAPIError: If circuit is open or request fails.
        """
        if not await self._should_allow_request():
            raise ExternalAPIError(
                service=self.service_name,
                message=f"{self.service_name}は現在利用できません（サーキットブレーカー作動中）",
            )

        try:
            result = await func(*args, **kwargs)
            await self._record_success()
            return result
        except Exception as e:
            await self._record_failure()
            raise
