from dataclasses import dataclass


@dataclass(kw_only=True, slots=True)
class Notification:
    subject: str
    body: str
