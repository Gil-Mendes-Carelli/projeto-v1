import re
from typing import Literal, cast

Descriptor = Literal["A", "B", "C", "D", "E", "F"]
Result = Descriptor | None

DESCRIPTOR_MARKER_PATTERN: re.Pattern[str] = re.compile(
    r"\bDESCRITOR\b",
    re.IGNORECASE,
)
DESCRIPTOR_VALUE_PATTERN: re.Pattern[str] = re.compile(
    r"\bDESCRITOR\b[ \t]*(?:(?::|=)[ \t]*|[ \t]*(?:\r?\n[ \t]*)?)"
    r"(?:[<\[(][ \t]*)?([A-F])\b",
    re.IGNORECASE,
)
DESCRIPTOR_ONLY_PATTERN: re.Pattern[str] = re.compile(
    r"^[ \t\r\n]*[<\[(]?[ \t]*([A-F])[ \t]*[>\])]?[.!?,;:]*[ \t\r\n]*$",
    re.IGNORECASE,
)


def extract_descriptor(answer: str) -> Descriptor | None:
    marker_matches: list[re.Match[str]] = list(
        DESCRIPTOR_MARKER_PATTERN.finditer(answer)
    )

    if marker_matches:
        if len(marker_matches) != 1:
            return None

        value_matches: list[re.Match[str]] = list(
            DESCRIPTOR_VALUE_PATTERN.finditer(answer)
        )
        if len(value_matches) != 1:
            return None

        descriptor_value: str = value_matches[0].group(1).upper()
        return cast(Descriptor, descriptor_value)

    exact_match: re.Match[str] | None = DESCRIPTOR_ONLY_PATTERN.fullmatch(answer)
    if exact_match is None:
        return None

    descriptor_value = exact_match.group(1).upper()
    return cast(Descriptor, descriptor_value)


def is_valid_format(answer: str) -> Result:
    return extract_descriptor(answer)
