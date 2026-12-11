#!/usr/bin/env python3
"""Validate Markdown files for broken local links and unclosed code fences."""

from pathlib import Path
import re
import sys
from urllib.parse import unquote, urlsplit


LINK_PATTERN = re.compile(r"!?\[[^\]]*\]\((<[^>]+>|[^)\s]+)(?:\s+[^)]*)?\)")


def validate_markdown_file(path: Path) -> list[str]:
    errors = []
    lines = path.read_text(encoding="utf-8").splitlines()
    fence_char = None
    fence_length = 0

    for number, line in enumerate(lines, start=1):
        fence = re.match(r"^\s*(`{3,}|~{3,})", line)

        if fence:
            marker = fence.group(1)
            char = marker[0]

            if fence_char is None:
                fence_char = char
                fence_length = len(marker)
            elif char == fence_char and len(marker) >= fence_length:
                fence_char = None
                fence_length = 0

            continue

        if fence_char is not None:
            continue

        for match in LINK_PATTERN.finditer(line):
            target = match.group(1).strip("<>")
            parsed = urlsplit(target)

            if parsed.scheme or parsed.netloc or not parsed.path:
                continue

            local_path = unquote(parsed.path)
            resolved = (path.parent / local_path).resolve()

            if not resolved.exists():
                errors.append(
                    f"{path}:{number}: missing local link or image: {target}"
                )

    if fence_char is not None:
        errors.append(f"{path}: unclosed Markdown code fence")

    return errors


def validate_repository(root: Path) -> list[str]:
    errors = []
    markdown_files = sorted(
        path for path in root.rglob("*.md")
        if ".git" not in path.parts
        and ".venv" not in path.parts
        and "venv" not in path.parts
    )

    for path in markdown_files:
        errors.extend(validate_markdown_file(path))

    if not markdown_files:
        errors.append("No Markdown files found.")

    return errors


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (
        Path(__file__).resolve().parent.parent
    )

    errors = validate_repository(root)

    if errors:
        print(f"Repository validation failed: {len(errors)} issue(s)")
        for error in errors:
            print(f"- {error}")
        return 1

    count = sum(
        1 for path in root.rglob("*.md")
        if ".git" not in path.parts
        and ".venv" not in path.parts
        and "venv" not in path.parts
    )
    print(f"Repository validation passed: {count} Markdown file(s) checked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
