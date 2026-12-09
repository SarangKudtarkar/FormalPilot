"""Allowlisted FormalPilot tool dispatch boundary.

Add tool implementations here. Never dispatch arbitrary model-provided names
or shell strings; map declared function names to explicit Python callables.
"""

from collections.abc import Callable
from typing import Any


_ALLOWED_TOOLS: dict[str, Callable[..., Any]] = {}


def register_tool(name: str, function: Callable[..., Any]) -> None:
    if not name or name in _ALLOWED_TOOLS:
        raise ValueError(f"Invalid or duplicate tool name: {name!r}")
    _ALLOWED_TOOLS[name] = function


def execute_tool(name: str, arguments: dict[str, Any]) -> Any:
    function = _ALLOWED_TOOLS.get(name)
    if function is None:
        raise ValueError(f"Tool is not allowlisted: {name}")
    return function(**arguments)
