from app.core.i18n import detect_from_header, normalize_locale, resolve_locale


def test_normalize_zh():
    assert normalize_locale("zh-Hans") == "zh-CN"
    assert normalize_locale("zh-Hant") == "zh-TW"
    assert normalize_locale("zh-CN") == "zh-CN"
    assert normalize_locale("ms-MY") is None or normalize_locale("ms-MY") == "ms"


def test_normalize_legacy_locales():
    assert normalize_locale("tl") == "tl"
    assert normalize_locale("fil") == "tl"
    assert normalize_locale("jv") == "jv"
    assert normalize_locale("bn") == "bn"
    assert normalize_locale("km") == "km"
    assert normalize_locale("lo") == "lo"
    assert normalize_locale("my") == "my"


def test_detect_from_header():
    assert detect_from_header("ms-MY,ms;q=0.9,en;q=0.8") == "ms"
    assert detect_from_header("zh-CN,zh;q=0.9") == "zh-CN"
    assert detect_from_header("") == "en"
    assert detect_from_header(None) == "en"


def test_resolve_priority():
    assert resolve_locale(cookie_locale="ms", accept_language="en") == "ms"
    assert resolve_locale(user_locale="zh-TW", accept_language="en") == "zh-TW"
    assert resolve_locale(org_locale="ms", accept_language="en-US") == "ms"
    assert resolve_locale(accept_language="fr-FR,fr;q=0.9") == "fr"
