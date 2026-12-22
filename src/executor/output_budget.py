"""A method's own output ceiling and thinking effort, propagated through retries/fallbacks."""
from contextlib import contextmanager
from contextvars import ContextVar

_LIMIT = ContextVar('method_output_token_limit', default=None)
_EFFORT = ContextVar('method_thinking_effort', default=None)


def current():
    return _LIMIT.get()


@contextmanager
def limit(tokens):
    previous = current()
    effective = min(previous, tokens) if previous and tokens else previous or tokens
    token = _LIMIT.set(effective)
    try:
        yield
    finally:
        _LIMIT.reset(token)


def current_effort():
    return _EFFORT.get()


@contextmanager
def effort(level):
    """Run the calls inside at this effort whatever the input's size, streaming, instead of the house defaults
    (which run Claude without thinking in sync mode and lower the effort on long inputs)."""
    token = _EFFORT.set(level)
    try:
        yield
    finally:
        _EFFORT.reset(token)
