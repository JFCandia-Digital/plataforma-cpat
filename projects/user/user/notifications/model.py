from dataclasses import dataclass

@dataclass(kw_only=False, slots=False)
class Notification:
    subject: str
    body: str