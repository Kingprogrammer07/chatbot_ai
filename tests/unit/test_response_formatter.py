from app.services.ai.language import Language
from app.services.external.response_formatter import _resolve_jsonpath, format_response


def test_resolve_jsonpath_basic():
    raw = {"data": {"status": "in_transit", "loc": "Tashkent"}}
    assert _resolve_jsonpath(raw, "$.data.status") == "in_transit"
    assert _resolve_jsonpath(raw, "data.loc") == "Tashkent"
    assert _resolve_jsonpath(raw, "$.missing") is None


def test_resolve_jsonpath_index():
    raw = {"items": [{"name": "a"}, {"name": "b"}]}
    assert _resolve_jsonpath(raw, "$.items[1].name") == "b"
    assert _resolve_jsonpath(raw, "$.items[5].name") is None


def test_format_response_picks_language_template():
    raw = {"data": {"status": "delivered", "loc": "TAS"}}
    mapping = {
        "status": "$.data.status",
        "loc": "$.data.loc",
        "template_uz": "Holat: {status}, joy: {loc}",
        "template_ru": "Статус: {status}, место: {loc}",
        "template_en": "Status: {status}, loc: {loc}",
    }
    out = format_response(raw, mapping, Language.UZBEK_LATIN)
    assert out == "Holat: delivered, joy: TAS"
    out_ru = format_response(raw, mapping, Language.RUSSIAN)
    assert out_ru == "Статус: delivered, место: TAS"


def test_format_response_falls_back_to_english():
    raw = {"x": "y"}
    mapping = {"x": "$.x", "template_en": "X is {x}"}
    out = format_response(raw, mapping, Language.UZBEK_CYRILLIC)
    assert out == "X is y"


def test_format_response_missing_field_keeps_template_safe():
    raw = {"x": "y"}
    mapping = {"missing": "$.absent", "template_en": "Got {missing}"}
    out = format_response(raw, mapping, Language.ENGLISH)
    assert "—" in out
