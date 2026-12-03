"""Offline HTML extraction test with sample markup, not official curriculum content."""
from knowledge.source_loader import extract_curriculum_text


def test_parser_ignores_nav_and_scripts():
    sample = '<html><nav>Menu</nav><main><h1>Mathematics Grade 6</h1><p>Sample lesson text.</p></main><script>secret()</script></html>'
    output = extract_curriculum_text(sample)
    assert "Mathematics Grade 6" in output
    assert "Sample lesson" in output
    assert "Menu" not in output and "secret()" not in output
