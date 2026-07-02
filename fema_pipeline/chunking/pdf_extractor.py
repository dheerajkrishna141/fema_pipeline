from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import fitz


def extract_pages(pdf_path: Path) -> Iterator[tuple[int, str]]:
    with fitz.open(str(pdf_path)) as doc:
        for page in doc:
            text = page.get_text()
            if text.strip():
                yield page.number + 1, text
