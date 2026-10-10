"""Protect explicit prose blocks while legacy mathematical tokens normalize."""
from __future__ import annotations
import re


def protect_literals(source: str) -> tuple[str, dict[str, str]]:
    result: list[str] = []
    originals: dict[str, str] = {}
    cursor = 0
    pattern = re.compile(r"\\(?:text|mbox)\s*\{")
    while (match := pattern.search(source, cursor)) is not None:
        depth, end = 1, match.end()
        while end < len(source) and depth:
            if source[end] == "\\":
                end += 2
                continue
            if source[end] == "{": depth += 1
            elif source[end] == "}": depth -= 1
            end += 1
        if depth:
            break  # Incomplete authoring stays visible to the existing parser.
        token = "\ue000" + str(len(originals)) + "\ue001"
        originals[token] = source[match.start():end]
        result.extend((source[cursor:match.start()], token))
        cursor = end
    result.append(source[cursor:])
    return "".join(result), originals
