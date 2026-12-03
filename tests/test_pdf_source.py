"""Offline test of grade selection (no real curriculum download required)."""
from pathlib import Path
from knowledge.source_loader import extract_grade6_pdf_text


def test_selects_only_grade6(monkeypatch, tmp_path):
    class Page:
        def __init__(self, value):
            self.value = value
        def extract_text(self):
            return self.value

    class Reader:
        def __init__(self, path):
            assert str(path).endswith("example.pdf")
            self.pages = [
                Page("Contents\nMathematics, Grade 6........325\nMathematics, Grade 7........384"),
                Page("Mathematics, Grade 6\nExpectations by strand\nA. Social-Emotional Learning\n" + "Important overview text. " * 150),
                Page("B. Number\nB1. Number Sense\n" + "Fractions, integers, and rational number expectations. " * 90),
                Page("Mathematics, Grade 7\nExpectations by strand\n" + "Grade 7 expectations. " * 100),
            ]
    import pypdf
    monkeypatch.setattr(pypdf, "PdfReader", Reader)
    pdf = tmp_path / "example.pdf"
    pdf.write_bytes(b"placeholder")
    text = extract_grade6_pdf_text(pdf)
    assert "Fractions, integers" in text
    assert "Mathematics, Grade 7" not in text
    assert "PDF page 2" in text
    assert "PDF page 3" in text


def test_missing_pdf_instructions(monkeypatch, tmp_path):
    import knowledge.source_loader as loader
    monkeypatch.setattr(loader, "CURRICULUM_PDF_PATH", tmp_path / "missing.pdf")
    try:
        loader.fetch_curriculum()
    except FileNotFoundError as exc:
        assert "Download it from" in str(exc)
        assert "missing.pdf" in str(exc)
    else:
        raise AssertionError("Expected a clear missing-source error")
