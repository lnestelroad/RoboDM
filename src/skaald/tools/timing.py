"""Tool execution timing decorator.

Note: ParamSpec cannot be used with PEP 695 bracket syntax, so we use
traditional ParamSpec declaration. Type checkers will verify correctness.
"""

import time
from collections.abc import Callable
from functools import wraps
from typing import ParamSpec, TypeVar

from skaald.models import ToolResponse

P = ParamSpec("P")
T = TypeVar("T")


def timed_tool(  # noqa: UP047
    func: Callable[P, ToolResponse[T]],
) -> Callable[P, ToolResponse[T]]:
    """Decorate function with time tool execution and inject into ToolResponse.

    Args:
        func: Tool function that returns ToolResponse[T]

    Returns:
        Wrapped function with execution_time_ms populated

    Example:
        @timed_tool
        def read_note(ctx, vault: str, file: str) -> ToolResponse[str]:
            # ... implementation ...
            return ToolResponse(status=ToolStatus.SUCCESS, payload=content)

    """

    @wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> ToolResponse[T]:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed_ms = (time.perf_counter() - start) * 1000

        # Inject execution time into ToolResponse
        if isinstance(result, ToolResponse):
            result.execution_time_ms = elapsed_ms

        return result

    return wrapper
