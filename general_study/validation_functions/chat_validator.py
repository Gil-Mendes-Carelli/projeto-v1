import re
from typing import Literal
from pydantic import BaseModel, ValidationError

EXPECTED_FORMAT: re.Pattern = re.compile(
    r"DESCRITOR\s*\n\s*([A-F])\s*\n\s*NOTA\s*\n\s*(\d+)"
)


class Result(BaseModel):
    descriptor: Literal["A", "B", "C", "D", "E", "F"]
    grade: Literal[0, 40, 80, 120, 160, 200]

def is_valid_format(answer: str) -> bool:
    match: re.Match | None = EXPECTED_FORMAT.fullmatch(answer.strip())
    if not match:
        return False
    try:
        Result(descriptor=match.group(1), grade=int(match.group(2)))
    except ValidationError:
        return False
    return True
    
    