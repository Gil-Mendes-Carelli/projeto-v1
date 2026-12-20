import re
from typing import Literal, cast

Descriptor = Literal["A", "B", "C", "D", "E", "F"]
ClassificationValue = Literal["0", "1"]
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
CLASSIFICATION_VALUE_PATTERN: re.Pattern[str] = re.compile(
    r"^[ \t\r\n]*(?:(?P<file_name>[^;\r\n]+)[ \t]*;[ \t]*)?"
    r"(?P<classification>[01])[ \t\r\n]*$"
)


def grading_descriptor_extract(answer: str) -> Descriptor | None:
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
    return descriptor_value


def class_descriptor_extract(answer: str) -> ClassificationValue | None:
    classification_match: re.Match[str] | None = (
        CLASSIFICATION_VALUE_PATTERN.fullmatch(answer)
    )
    if classification_match is None:
        return None

    file_name: str | None = classification_match.group("file_name")
    if file_name is not None and not file_name.strip():
        return None

    classification_value: str = classification_match.group("classification")
    return cast(ClassificationValue, classification_value)
