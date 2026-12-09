"""Where a running daemon can be reached."""

from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class RuntimeInfo:
    name: str
    pid: int
    port: int
    started_at: str

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "RuntimeInfo":
        return cls(
            name=str(data["name"]),
            pid=int(data["pid"]),
            port=int(data["port"]),
            started_at=str(data["started_at"]),
        )
