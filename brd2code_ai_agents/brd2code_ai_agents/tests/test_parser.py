from app.parser import parse_brd
import pytest

def test_parse_sample_brd():
    parsed=parse_brd("data/sample_brds/order_discount.md")
    assert parsed.has_interface_section
    assert parsed.word_count > 0
    assert parsed.content_sha256

def test_reject_wrong_extension(tmp_path):
    p=tmp_path/"bad.pdf"; p.write_text("hello")
    with pytest.raises(ValueError): parse_brd(p)

def test_reject_empty(tmp_path):
    p=tmp_path/"empty.md"; p.write_text(" ")
    with pytest.raises(ValueError): parse_brd(p)
