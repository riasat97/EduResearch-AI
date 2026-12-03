"""Design 1.a.2.b — extract official Grade 6 Mathematics expectations from the curriculum PDF."""
from __future__ import annotations

import re
from pathlib import Path

from config import CURRICULUM_PDF_PATH, SOURCE_URL


def extract_curriculum_text(html: str) -> str:
    """Legacy HTML extraction helper retained for the existing unit tests.

    The official curriculum webpage currently needs JavaScript, so live
    indexing uses the official PDF instead of this HTML extractor.
    """
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "svg"]):
        tag.decompose()
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = main.get_text("\n", strip=True)
    return re.sub(r"\n{3,}", "\n\n", text).strip()


def extract_grade6_pdf_text(pdf_path: Path) -> str:
    """Select only Grade 6 pages, stopping before Grade 7.

    The ministry's Grades 1–8 PDF contains several grades, so indexing the
    entire document would contaminate answers with other grade expectations.
    PDF page markers are added for traceability within retrieved chunks.
    """
    from pypdf import PdfReader

    reader = PdfReader(str(pdf_path))
    grade6_heading = re.compile(r"Mathematics\s*,?\s*Grade\s*6\b", re.IGNORECASE)
    grade7_heading = re.compile(r"Mathematics\s*,?\s*Grade\s*7\b", re.IGNORECASE)
    collected: list[str] = []
    started = False
    first_page: int | None = None
    last_page: int | None = None

    for page_number, page in enumerate(reader.pages, start=1):
        page_text = (page.extract_text() or "").strip()
        if not page_text:
            continue
        normalized = re.sub(r"\s+", " ", page_text)
        # Both cues prevent confusing a table-of-contents reference with the
        # actual beginning of the Grade 6 curriculum section.
        if not started:
            if (grade6_heading.search(normalized[:200]) and "Expectations by strand" in normalized[:500] and "Social-Emotional" in normalized[:1200]):
                started = True
                first_page = page_number
            else:
                continue
        elif grade7_heading.search(normalized[:200]) and "Expectations by strand" in normalized[:500]:
            break

        last_page = page_number
        collected.append(f"[Official Ontario Mathematics Curriculum — PDF page {page_number}]\n{page_text}")

    text = "\n\n".join(collected).strip()
    if len(text) < 3000 or not re.search(r"\bB1\.?\s*Number\s*Sense", re.sub(r"\s+", " ", text), re.IGNORECASE):
        raise ValueError(
            "Grade 6 curriculum section could not be extracted from the PDF. "
            "Verify that the file is the Ontario Curriculum Grades 1–8: Mathematics (2020)."
        )
    print(f"[Design 1.a.2.b] Source: Ontario Mathematics 2020 (Grade 6 only)")
    print(f"[Design 1.a.2.b] PDF pages selected: {first_page}–{last_page}")
    print(f"[Design 1.a.2.b] Extracted characters: {len(text)}")
    return text


def fetch_curriculum(url: str = SOURCE_URL, *, snapshot: Path | None = None) -> str:
    """Read the local official PDF and optionally save a plain-text snapshot.

    The *url* argument is retained for backwards compatibility and source
    attribution; the bytes are read from CURRICULUM_PDF_PATH.
    """
    pdf_path = CURRICULUM_PDF_PATH
    if not pdf_path.is_file():
        raise FileNotFoundError(
            f"Official Ontario curriculum PDF not found: {pdf_path}\n"
            f"Download it from: {SOURCE_URL}\n"
            "Save it with the exact filename shown above, then rerun --index."
        )
    text = extract_grade6_pdf_text(pdf_path)
    if snapshot is not None:
        snapshot.parent.mkdir(parents=True, exist_ok=True)
        snapshot.write_text(text, encoding="utf-8")
        print(f"[Design 1.a.2.b] Local text snapshot: {snapshot}")
    return text
