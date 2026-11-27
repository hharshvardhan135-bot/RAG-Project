from app.utils.text_cleaner import clean_text


def test_clean_text_preserves_content_and_normalizes_whitespace():
    assert clean_text("  Heading  \n\n\n A\tB\u00ad\x00  ") == "Heading\n\nA B"
