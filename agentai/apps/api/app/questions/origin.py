"""Source tags are data, never URLs to fetch or instructions to execute."""
import re


def valid_origin(kind: str, refs: list[str]) -> bool:
    if kind == "ORIGINAL":
        return not refs
    return kind == "GENERATED" and len(refs) == 1 and re.fullmatch(
        r"ai-call:[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", refs[0]
    ) is not None
