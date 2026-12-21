import re
from pathlib import PureWindowsPath


def safe(name: str) -> str:
    if (
        not name
        or len(name) > 200
        or re.search(r'[<>:"/\\|?*\x00-\x1f\u202a-\u202e]|[ .]$', name)
        or PureWindowsPath(name).is_reserved()
    ):
        raise ValueError("Invalid Windows filename")
    return name
