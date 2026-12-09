"""JSON-lines wire format shared by the CLI and the daemon."""

import json

ENCODING = "utf-8"


class MessageCodec:
    """One JSON object per line, UTF-8 encoded."""

    def encode(self, message: dict) -> bytes:
        return (json.dumps(message) + "\n").encode(ENCODING)

    def decode(self, line: bytes) -> dict:
        message = json.loads(line.decode(ENCODING))
        if not isinstance(message, dict):
            raise ValueError("Protocol messages must be JSON objects")
        return message
