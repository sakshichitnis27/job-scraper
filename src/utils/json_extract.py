from __future__ import annotations

import json
import re
from typing import Any, Iterable


def decode_js_string(value: str) -> str:
    return bytes(value, "utf-8").decode("unicode_escape")


def json_parse_payloads(text: str, markers: Iterable[str]) -> list[Any]:
    marker_list = list(markers)
    payloads: list[Any] = []
    pattern = re.compile(r"JSON\.parse\(\"((?:\\.|[^\"\\])*)\"\)", re.DOTALL)
    for match in pattern.finditer(text):
        encoded = match.group(1)
        if not any(marker in encoded for marker in marker_list):
            continue
        decoded = decode_js_string(encoded)
        if not any(marker in decoded for marker in marker_list):
            continue
        payloads.append(json.loads(decoded))
    return payloads


def extract_balanced(text: str, start: int, opener: str = "{", closer: str = "}") -> str:
    depth = 0
    in_string = False
    quote = ""
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == quote:
                in_string = False
            continue
        if char in {"'", '"'}:
            in_string = True
            quote = char
            continue
        if char == opener:
            depth += 1
        elif char == closer:
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise ValueError("No balanced JSON-like block found")


def extract_json_array_after_assignment(text: str, variable_name: str) -> list[Any]:
    match = re.search(rf"(?:const|let|var)?\s*{re.escape(variable_name)}\s*=\s*\[", text)
    if not match:
        return []
    start = text.find("[", match.start())
    block = extract_balanced(text, start, "[", "]")
    return json.loads(block)


def extract_json_object_near_marker(text: str, marker: str) -> dict[str, Any]:
    marker_index = text.find(marker)
    if marker_index == -1:
        return {}
    start = text.rfind("{", 0, marker_index)
    while start != -1:
        try:
            block = extract_balanced(text, start, "{", "}")
            return json.loads(block)
        except (ValueError, json.JSONDecodeError):
            start = text.rfind("{", 0, start)
    return {}
