from __future__ import annotations

import time
from collections.abc import Callable
from typing import Any


def count_calls(func: Callable[..., Any]) -> Callable[..., Any]:
    raise NotImplementedError


def retry(
    times: int = 3,
    *,
    exceptions: type[BaseException] | tuple[type[BaseException], ...] = (Exception,),
    base_delay: float = 0.1,
    factor: float = 2.0,
    sleep: Callable[[float], None] = time.sleep,
) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    raise NotImplementedError


def memoize(func: Callable[..., Any]) -> Callable[..., Any]:
    raise NotImplementedError
