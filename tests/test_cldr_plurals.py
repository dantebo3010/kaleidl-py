"""CLDR cardinal plural categories in Fluent selector expressions
(MN 112 "Label catalog messages", metanorma/docs#28): the catalog
declares its language through the reserved `_locale` entry, and a
selector whose key matches no exact value classifies an integer into
its CLDR cardinal category — `zero`, `one`, `two`, `few`, `many` —
falling back to `*[default]` otherwise.

Mirror of the core's tests/cldr_plurals.rs and the TypeScript port's
test/cldr-plurals.test.ts.
"""

from kaleidl import render


def eval_pattern(pattern: str, locale: str, n: str) -> str:
    return render("{msg}", {
        "n": n,
        "labels": {"_locale": locale, "msg": pattern},
    })


def test_russian_clauses_classify_into_one_few_and_many():
    p = "{ $n -> [one] { $n } пункт [few] { $n } пункта *[many] { $n } пунктов }"
    assert eval_pattern(p, "ru", "1") == "1 пункт"
    assert eval_pattern(p, "ru", "2") == "2 пункта"
    assert eval_pattern(p, "ru", "5") == "5 пунктов"
    assert eval_pattern(p, "ru", "11") == "11 пунктов"
    assert eval_pattern(p, "ru", "21") == "21 пункт"
    assert eval_pattern(p, "ru", "22") == "22 пункта"


def test_arabic_classifies_into_all_six_cldr_categories():
    p = "{ $n -> [zero] z [one] o [two] t [few] { $n } f [many] { $n } m *[other] { $n } x }"
    assert eval_pattern(p, "ar", "0") == "z"
    assert eval_pattern(p, "ar", "1") == "o"
    assert eval_pattern(p, "ar", "2") == "t"
    assert eval_pattern(p, "ar", "10") == "10 f"
    assert eval_pattern(p, "ar", "11") == "11 m"
    assert eval_pattern(p, "ar", "99") == "99 m"
    assert eval_pattern(p, "ar", "100") == "100 x"


def test_an_exact_key_match_precedes_the_plural_category():
    p = "{ $n -> [1] first [one] { $n } item *[other] { $n } items }"
    assert eval_pattern(p, "ru", "1") == "first"
    assert eval_pattern(p, "ru", "21") == "21 item"
    assert eval_pattern(p, "ru", "5") == "5 items"


def test_the_locale_defaults_to_en_and_category_free_locales_fall_to_default():
    p = "{ $n -> [one] { $n } clause *[other] { $n } clauses }"
    assert eval_pattern(p, "en", "1") == "1 clause"
    assert eval_pattern(p, "en", "2") == "2 clauses"
    # A category-free locale (ja) and a fractional value carry no
    # category: the default arm decides.
    assert eval_pattern(p, "ja", "1") == "1 clauses"
    assert eval_pattern(p, "en", "1.5") == "1.5 clauses"
