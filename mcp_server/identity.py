"""Proves to the MCP server who is asking.

The app signs the employee ID after sign-in and sends it in a request header. The language model never
sees this note and has no way to write one, so it cannot pretend to be somebody else.
Both the app and the MCP server import this file. They share APP_SECRET.
"""

import os

from itsdangerous import BadSignature, URLSafeTimedSerializer

HEADER = "x-employee"
MAX_AGE_SECONDS = 300      # long enough for one question, short enough to be useless later

_signer = URLSafeTimedSerializer(os.environ["APP_SECRET"], salt="employee-for-mcp")


def sign(employee_id: str) -> str:
    return _signer.dumps(employee_id)


def read(note: str | None) -> str | None:
    """The employee ID, or None if the note is missing, changed or too old."""
    try:
        return _signer.loads(note or "", max_age=MAX_AGE_SECONDS)
    except BadSignature:      # also covers an expired note
        return None
