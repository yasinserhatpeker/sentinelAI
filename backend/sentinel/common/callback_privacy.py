"""Keeps the one-time code and state of a sign-in callback out of logs and request telemetry.

Spec social-sign-in. Google, GitHub and company providers return both in the callback address.
"""

import logging
import re

_CALLBACK_QUERY = re.compile(r"(/api/auth/v1/(?:sso|social/[a-z]+)/callback/)\?\S*")
_QUERY_ATTRIBUTES = ("url.query",)


def without_callback_query(text: str) -> str:
    return _CALLBACK_QUERY.sub(r"\1", text)


class CallbackQueryLogFilter(logging.Filter):
    def filter(self, record):
        if isinstance(record.args, tuple):
            record.args = tuple(without_callback_query(item) if isinstance(item, str) else item for item in record.args)
        record.msg = without_callback_query(record.msg) if isinstance(record.msg, str) else record.msg
        return True


def hide_callback_query(span, request) -> None:
    """OpenTelemetry request hook: rewrite address attributes set when the span started."""

    if not span.is_recording() or without_callback_query(request.get_full_path()) == request.get_full_path():
        return
    for name, value in dict(span.attributes or {}).items():
        if name in _QUERY_ATTRIBUTES:
            span.set_attribute(name, "")
        elif isinstance(value, str):
            span.set_attribute(name, without_callback_query(value))
