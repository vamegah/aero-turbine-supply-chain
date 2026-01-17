"""
Asynchronous utility functions for concurrent processing.
"""

import asyncio
import functools
import time
from collections import defaultdict
from typing import (
    Any,
    AsyncGenerator,
    Callable,
    List,
    Optional,
    Tuple,
    Type,
    TypeVar,
)

T = TypeVar("T")
R = TypeVar("R")


async def async_retry(
    func: Callable[..., Any],
    max_retries: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
) -> Any:
    """
    Retry async function with exponential backoff.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retries
        delay: Initial delay in seconds
        backoff: Backoff multiplier
        exceptions: Exceptions to catch

    Returns:
        Function result

    Raises:
        Exception: After max retries
    """
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return await func()
        except exceptions as e:
            last_exception = e

            if attempt == max_retries:
                break

            wait_time = delay * (backoff**attempt)
            await asyncio.sleep(wait_time)

    raise last_exception or Exception(f"Function failed after {max_retries} retries")


def async_timeout(timeout: float):
    """
    Decorator to add timeout to async function.

    Args:
        timeout: Timeout in seconds

    Returns:
        Decorated function
    """

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=timeout)
            except asyncio.TimeoutError:
                raise TimeoutError(
                    f"Function {func.__name__} timed out after {timeout} seconds"
                )

        return wrapper

    return decorator


async def async_batch_process(
    items: List[T],
    process_func: Callable[[T], Any],
    batch_size: int = 10,
    max_concurrent: int = 5,
) -> List[Any]:
    """
    Process items in batches with concurrency limit.

    Args:
        items: Items to process
        process_func: Async processing function
        batch_size: Size of each batch
        max_concurrent: Maximum concurrent batches

    Returns:
        List of results
    """
    results = []

    # Split items into batches
    batches = [items[i : i + batch_size] for i in range(0, len(items), batch_size)]

    # Process batches with semaphore for concurrency control
    semaphore = asyncio.Semaphore(max_concurrent)

    async def process_batch(batch: List[T]) -> List[Any]:
        async with semaphore:
            batch_results = []
            for item in batch:
                try:
                    result = await process_func(item)
                    batch_results.append(result)
                except Exception as e:
                    # Log error and continue with next item
                    batch_results.append({"error": str(e), "item": item})
            return batch_results

    # Process all batches concurrently
    batch_tasks = [process_batch(batch) for batch in batches]
    batch_results_list = await asyncio.gather(*batch_tasks, return_exceptions=True)

    # Flatten results
    for batch_results in batch_results_list:
        if isinstance(batch_results, Exception):
            results.append({"error": str(batch_results)})
        else:
            results.extend(batch_results)

    return results


async def async_parallel_execute(
    tasks: List[Callable[[], Any]], max_concurrent: int = 10
) -> List[Any]:
    """
    Execute multiple async tasks in parallel with concurrency limit.

    Args:
        tasks: List of async callables
        max_concurrent: Maximum concurrent tasks

    Returns:
        List of results in order
    """
    semaphore = asyncio.Semaphore(max_concurrent)

    async def execute_with_semaphore(task: Callable[[], Any]) -> Any:
        async with semaphore:
            return await task()

    # Create tasks
    task_coroutines = [execute_with_semaphore(task) for task in tasks]

    # Execute and gather results
    results = await asyncio.gather(*task_coroutines, return_exceptions=True)

    return results


def async_throttle(rate_limit: float):
    """
    Decorator to throttle async function calls.

    Args:
        rate_limit: Maximum calls per second

    Returns:
        Decorated function
    """
    last_called = defaultdict(float)
    min_interval = 1.0 / rate_limit

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            # Use function name as key
            key = func.__name__
            now = time.time()

            # Check if we need to wait
            elapsed = now - last_called.get(key, 0)
            if elapsed < min_interval:
                wait_time = min_interval - elapsed
                await asyncio.sleep(wait_time)

            # Update last called time
            last_called[key] = time.time()

            # Execute function
            return await func(*args, **kwargs)

        return wrapper

    return decorator


def async_cache(ttl: Optional[float] = None, maxsize: Optional[int] = 128):
    """
    Async cache decorator with TTL support.

    Args:
        ttl: Time to live in seconds
        maxsize: Maximum cache size

    Returns:
        Decorated function
    """
    cache = {}
    cache_expiry = {}
    cache_order = []

    def decorator(func: Callable[..., Any]) -> Callable[..., Any]:
        @functools.wraps(func)
        async def wrapper(*args, **kwargs) -> Any:
            # Create cache key
            key = (args, frozenset(kwargs.items()))

            # Check cache
            now = time.time()
            if key in cache:
                if ttl is None or (now - cache_expiry[key]) < ttl:
                    # Update access order
                    if key in cache_order:
                        cache_order.remove(key)
                    cache_order.append(key)
                    return cache[key]
                else:
                    # Expired, remove from cache
                    del cache[key]
                    del cache_expiry[key]
                    cache_order.remove(key)

            # Execute function
            result = await func(*args, **kwargs)

            # Cache result
            cache[key] = result
            cache_expiry[key] = now
            cache_order.append(key)

            # Enforce maxsize
            if maxsize and len(cache) > maxsize:
                oldest_key = cache_order.pop(0)
                del cache[oldest_key]
                del cache_expiry[oldest_key]

            return result

        return wrapper

    return decorator


def async_measure_time(func: Callable[..., Any]) -> Callable[..., Any]:
    """
    Decorator to measure async function execution time.

    Args:
        func: Async function to measure

    Returns:
        Decorated function
    """

    @functools.wraps(func)
    async def wrapper(*args, **kwargs) -> Any:
        start_time = time.perf_counter()
        try:
            result = await func(*args, **kwargs)
            return result
        finally:
            end_time = time.perf_counter()
            execution_time = end_time - start_time

            # Get function name
            if hasattr(func, "__self__"):
                class_name = func.__self__.__class__.__name__
                func_name = f"{class_name}.{func.__name__}"
            else:
                func_name = func.__name__

            print(f"{func_name} executed in {execution_time:.4f} seconds")

    return wrapper


async def async_generator_to_list(async_gen: AsyncGenerator[T, None]) -> List[T]:
    """
    Convert async generator to list.

    Args:
        async_gen: Async generator

    Returns:
        List of items
    """
    return [item async for item in async_gen]


async def list_to_async_generator(items: List[T]) -> AsyncGenerator[T, None]:
    """
    Convert list to async generator.

    Args:
        items: List of items

    Returns:
        Async generator
    """
    for item in items:
        yield item
        await asyncio.sleep(0)  # Yield control


async def async_filter(
    async_iter: AsyncGenerator[T, None], predicate: Callable[[T], bool]
) -> AsyncGenerator[T, None]:
    """
    Async filter for async generators.

    Args:
        async_iter: Async generator
        predicate: Filter predicate

    Returns:
        Filtered async generator
    """
    async for item in async_iter:
        if predicate(item):
            yield item


async def async_map(
    async_iter: AsyncGenerator[T, None], mapper: Callable[[T], R]
) -> AsyncGenerator[R, None]:
    """
    Async map for async generators.

    Args:
        async_iter: Async generator
        mapper: Mapping function

    Returns:
        Mapped async generator
    """
    async for item in async_iter:
        yield mapper(item)


async def async_reduce(
    async_iter: AsyncGenerator[T, None], reducer: Callable[[R, T], R], initial: R
) -> R:
    """
    Async reduce for async generators.

    Args:
        async_iter: Async generator
        reducer: Reduction function
        initial: Initial value

    Returns:
        Reduced value
    """
    accumulator = initial
    async for item in async_iter:
        accumulator = reducer(accumulator, item)
    return accumulator


class AsyncSemaphore:
    """Async semaphore with context manager support."""

    def __init__(self, value: int = 1):
        self._semaphore = asyncio.Semaphore(value)

    async def acquire(self) -> None:
        """Acquire semaphore."""
        await self._semaphore.acquire()

    def release(self) -> None:
        """Release semaphore."""
        self._semaphore.release()

    async def __aenter__(self) -> "AsyncSemaphore":
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb) -> None:
        self.release()


class AsyncRateLimiter:
    """Async rate limiter."""

    def __init__(self, rate: float):
        """
        Initialize rate limiter.

        Args:
            rate: Maximum operations per second
        """
        self.rate = rate
        self.interval = 1.0 / rate
        self.last_call = 0
        self.lock = asyncio.Lock()

    async def wait(self) -> None:
        """Wait if necessary to maintain rate limit."""
        async with self.lock:
            now = time.time()
            elapsed = now - self.last_call

            if elapsed < self.interval:
                wait_time = self.interval - elapsed
                await asyncio.sleep(wait_time)

            self.last_call = time.time()


class AsyncCircuitBreaker:
    """Async circuit breaker pattern implementation."""

    def __init__(
        self,
        failure_threshold: int = 5,
        recovery_timeout: float = 60.0,
        expected_exceptions: Tuple[Type[Exception], ...] = (Exception,),
    ):
        """
        Initialize circuit breaker.

        Args:
            failure_threshold: Number of failures before opening circuit
            recovery_timeout: Time before attempting to close circuit
            expected_exceptions: Exceptions that count as failures
        """
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.expected_exceptions = expected_exceptions

        self.failures = 0
        self.state = "CLOSED"  # CLOSED, OPEN, HALF_OPEN
        self.last_failure_time = 0
        self.lock = asyncio.Lock()

    async def call(self, func: Callable[..., Any], *args, **kwargs) -> Any:
        """
        Call function with circuit breaker protection.

        Args:
            func: Function to call
            *args: Function arguments
            **kwargs: Function keyword arguments

        Returns:
            Function result

        Raises:
            CircuitBreakerOpen: If circuit is open
            Exception: If function fails
        """
        async with self.lock:
            # Check circuit state
            if self.state == "OPEN":
                now = time.time()
                if now - self.last_failure_time >= self.recovery_timeout:
                    self.state = "HALF_OPEN"
                else:
                    raise CircuitBreakerOpen("Circuit breaker is open")

        try:
            result = await func(*args, **kwargs)

            # Success - reset if in HALF_OPEN state
            async with self.lock:
                if self.state == "HALF_OPEN":
                    self.state = "CLOSED"
                    self.failures = 0

            return result

        except self.expected_exceptions as e:
            async with self.lock:
                self.failures += 1
                self.last_failure_time = time.time()

                if self.failures >= self.failure_threshold:
                    self.state = "OPEN"

                elif self.state == "HALF_OPEN":
                    self.state = "OPEN"

            raise e


class CircuitBreakerOpen(Exception):
    """Exception raised when circuit breaker is open."""

    pass


async def async_retry_with_exponential_backoff(
    func: Callable[..., Any],
    max_retries: int = 5,
    initial_delay: float = 1.0,
    max_delay: float = 60.0,
    multiplier: float = 2.0,
    exceptions: Tuple[Type[Exception], ...] = (Exception,),
) -> Any:
    """
    Retry async function with exponential backoff and jitter.

    Args:
        func: Async function to retry
        max_retries: Maximum number of retries
        initial_delay: Initial delay in seconds
        max_delay: Maximum delay in seconds
        multiplier: Backoff multiplier
        exceptions: Exceptions to catch

    Returns:
        Function result

    Raises:
        Exception: After max retries
    """
    last_exception = None

    for attempt in range(max_retries + 1):
        try:
            return await func()
        except exceptions as e:
            last_exception = e

            if attempt == max_retries:
                break

            # Calculate delay with exponential backoff
            delay = min(initial_delay * (multiplier**attempt), max_delay)

            # Add jitter (±10%)
            jitter = delay * 0.1
            delay_with_jitter = delay + (jitter * (2 * (time.time() % 1) - 1))

            await asyncio.sleep(delay_with_jitter)

    raise last_exception or Exception(f"Function failed after {max_retries} retries")


class async_timeout_context:
    """
    Async context manager for timeout.

    Example:
        async with async_timeout_context(5.0):
            await long_running_task()
    """

    def __init__(self, timeout: float):
        self.timeout = timeout
        self.task = None

    async def __aenter__(self):
        self.task = asyncio.current_task()
        self.timeout_task = asyncio.create_task(self._timeout_watcher())
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.timeout_task.cancel()
        try:
            await self.timeout_task
        except asyncio.CancelledError:
            pass

    async def _timeout_watcher(self):
        await asyncio.sleep(self.timeout)
        if self.task and not self.task.done():
            self.task.cancel()


# Helper function to check if function is async
def is_async_function(func: Callable) -> bool:
    """
    Check if function is async.

    Args:
        func: Function to check

    Returns:
        True if function is async, False otherwise
    """
    return asyncio.iscoroutinefunction(func) or (
        hasattr(func, "__call__") and asyncio.iscoroutinefunction(func.__call__)
    )


# Async context manager for measuring execution time
class async_timer_context:
    """Async context manager for measuring execution time."""

    def __init__(self, name: str = "operation"):
        self.name = name
        self.start_time = None
        self.end_time = None

    async def __aenter__(self):
        self.start_time = time.perf_counter()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.end_time = time.perf_counter()
        self.elapsed = self.end_time - self.start_time
        print(f"{self.name} took {self.elapsed:.4f} seconds")

    def get_elapsed(self) -> float:
        """Get elapsed time in seconds."""
        if self.end_time and self.start_time:
            return self.end_time - self.start_time
        return 0.0
