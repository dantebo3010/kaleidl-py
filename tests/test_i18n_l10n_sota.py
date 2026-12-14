"""The i18n/l10n alignment (kaleidl-rs tests/i18n_l10n_sota.rs, mirrored
position for position): Fluent select expressions in the label catalog,
and the four national-standards character sequences.

* A catalog message may be a select expression —
  `{ $n -> [1] 1er *[other] { $n }e }` — chosen by exact match: the
  variant whose key equals the variable's value, else the starred
  default. The French ordinal is the motivating case: 1er, 2e, 3e. A
  variant pattern holds nested placeables, so a placeable's closing
  brace is found by brace depth, never by the next brace.
* The registry carries thirty-four built-ins: the iroha and gojuon
  katakana orderings, the Korean alphabet (hangul) and the Arabic abjad
  — a right-to-left sequence.

Every expectation below is the core's own string. The cases run against
the public pure surface (`resolve_message`, `Registry`, `value_for`),
which no backend delegates, and the engine-level cases force the pure
walk: the native backend carries the alignment only from the core rev
the distribution pins.
"""

from contextlib import contextmanager

import pytest

import kaleidl
from kaleidl import (
    BUILTIN_SEQUENCE_SPECS,
    Element,
    Engine,
    Registry,
    ResolutionError,
    load_lml,
    resolve_message,
    value_for,
)

# --- Fluent select expressions ---

FRENCH_ORDINAL = "{ $n -> [1] 1er *[other] { $n }e }"


def catalog(n=None, **messages):
    """Bindings over a host label catalog carrying the French ordinal;
    `n` is the element's sequence value, the keywords further catalog
    messages."""
    bindings = {"labels": {"fr_ordinal": FRENCH_ORDINAL, **messages}}
    if n is not None:
        bindings["n"] = n
    return bindings


@pytest.mark.parametrize(
    "n,expected", [("1", "1er"), ("2", "2e"), ("3", "3e")]
)
def test_the_french_ordinal_selects_by_exact_match_then_the_default(
    n, expected
):
    assert resolve_message("{fr_ordinal}", catalog(n)) == expected


@pytest.mark.parametrize(
    "n,expected", [("one", "premier"), ("2", "2e"), ("02", "02e")]
)
def test_a_variant_key_matches_its_value_exactly(n, expected):
    # Any key spelling is a key, and the match is textual: 02 is not 2.
    labels = {"fr_ordinal": "{ $n -> [one] premier *[other] { $n }e }"}
    assert resolve_message("{fr_ordinal}", {"n": n, "labels": labels}) == (
        expected
    )


def test_the_select_expression_closes_at_its_matching_brace():
    # The default variant's own placeable closes first; the braces do not
    # nest, so the message continues after the select expression.
    message = "Art. " + FRENCH_ORDINAL + " du présent document"
    assert resolve_message(message, catalog("2")) == (
        "Art. 2e du présent document"
    )


def test_a_select_expression_sits_inside_a_referenced_message():
    bindings = catalog("1", preamble="Premier article, {fr_ordinal}")
    assert resolve_message("{preamble}", bindings) == "Premier article, 1er"


def test_an_unbound_variable_takes_the_default_variant():
    # Nothing is bound to $n: the empty key matches no variant, the
    # default applies, and the missing Fluent variable renders empty.
    assert resolve_message("{fr_ordinal}", catalog()) == "e"


def test_an_unknown_variable_inside_a_variant_stays_a_literal():
    labels = {"signed": "{ $n -> [1] one *[other] { $n }/{ $sign } }"}
    assert resolve_message("{signed}", {"n": "2", "labels": labels}) == (
        "2/{$sign}"
    )


def test_text_escapes_are_literal_in_a_variant():
    # rhoella's text carries no escape sequences (the backslash is a
    # literal character): the escaped braces stay backslash-brace, which
    # unbalances the pattern — a profile parse error, not a silent
    # literal (MN 112 "Error reporting").
    labels = {"escaped": "{ $n -> [1] one *[other] \\{ $n \\}e } fin"}
    with pytest.raises(ResolutionError):
        resolve_message("{escaped}", {"n": "2", "labels": labels})


def test_an_escaped_brace_never_opens_a_select_expression():
    # The leading brace is escaped text (the backslash stays): no
    # select expression opens, and the one real placeable still renders.
    message = "\\{ $n -> [1] 1er *[other] { $n }e }"
    assert resolve_message(message, catalog("2")) == "\\2e"


def test_an_unclosed_placeable_is_a_profile_parse_error():
    # No closing brace: rhoella's parse classifies the pattern as junk,
    # and the catalog contract raises it rather than leaking a broken
    # pattern into a published label.
    with pytest.raises(ResolutionError) as raised:
        resolve_message("{ $n -> [1] 1er", catalog("2"))
    assert "catalog parse failed" in str(raised.value)


@pytest.mark.parametrize(
    "message",
    [
        "{ $n -> un *[other] des }",
        "{ $n -> [un }",
    ],
)
def test_a_malformed_select_expression_is_a_resolution_error(message):
    # rhoella's parse classifies every malformed shape as junk; the
    # catalog contract raises it as a profile parse error.
    with pytest.raises(ResolutionError) as raised:
        resolve_message(message, catalog("1"))
    assert "catalog parse failed" in str(raised.value)


def test_a_non_dollar_selector_target_is_an_unknown_reference():
    # A select target must be a $variable: a bare identifier names no
    # message, and the catalog contract raises the unknown reference
    # rather than rendering a tolerant default into a published label.
    with pytest.raises(ResolutionError) as raised:
        resolve_message("{ nombre -> [1] un *[other] des }", catalog("1"))
    assert "unknown message" in str(raised.value)


def test_a_select_expression_without_a_default_arm_is_a_contract_error():
    # A select expression with no default arm is malformed FTL: rhoella
    # classifies the message as junk, and the catalog contract surfaces
    # it as a profile error.
    labels = {"only_first": "{ $n -> [1] 1er }"}
    with pytest.raises(ResolutionError):
        resolve_message("{only_first}", {"n": "2", "labels": labels})


# --- the national-standards character sequences ---

IROHA = [
    "イ", "ロ", "ハ", "ニ", "ホ", "ヘ", "ト", "チ", "リ", "ヌ", "ル", "ヲ",
    "ワ", "カ", "ヨ", "タ", "レ", "ソ", "ツ", "ネ", "ナ", "ラ", "ム", "ウ",
    "ヰ", "ノ", "オ", "ク", "ヤ", "マ", "ケ", "フ", "コ", "エ", "テ", "ア",
    "サ", "キ", "ユ", "メ", "ミ", "シ", "ヱ", "ヒ", "モ", "セ", "ス",
]
KATAKANA = [
    "ア", "イ", "ウ", "エ", "オ", "カ", "キ", "ク", "ケ", "コ", "サ", "シ",
    "ス", "セ", "ソ", "タ", "チ", "ツ", "テ", "ト", "ナ", "ニ", "ヌ", "ネ",
    "ノ", "ハ", "ヒ", "フ", "ヘ", "ホ", "マ", "ミ", "ム", "メ", "モ", "ヤ",
    "ユ", "ヨ", "ラ", "リ", "ル", "レ", "ロ", "ワ", "ヲ", "ン",
]
HANGUL = [
    "가", "나", "다", "라", "마", "바", "사", "아", "자", "차", "카", "타",
    "파", "하",
]
ARABIC_ABJAD = [
    "أ", "ب", "ج", "د", "ه", "و", "ز", "ح", "ط", "ي", "ك", "ل", "م", "ن",
    "س", "ع", "ف", "ص", "ق", "ر", "ش", "ت", "ث", "خ", "ذ", "ض", "ظ", "غ",
]

# (instance name, the whole table, the writing direction if any).
SEQUENCES = [
    ("KatakanaIrohaCharacterSequence", IROHA, None),
    ("KatakanaCharacterSequence", KATAKANA, None),
    ("HangulCharacterSequence", HANGUL, None),
    ("ArabicAbjadCharacterSequence", ARABIC_ABJAD, "rtl"),
]
SEQUENCE_NAMES = [name for name, _, _ in SEQUENCES]

# The core's position oracle, mirrored position for position.
POSITION_ORACLE = [
    ("KatakanaIrohaCharacterSequence", 1, "イ"),
    ("KatakanaIrohaCharacterSequence", 2, "ロ"),
    ("KatakanaIrohaCharacterSequence", 3, "ハ"),
    ("KatakanaIrohaCharacterSequence", 47, "ス"),
    ("KatakanaCharacterSequence", 1, "ア"),
    ("KatakanaCharacterSequence", 2, "イ"),
    ("KatakanaCharacterSequence", 46, "ン"),
    ("HangulCharacterSequence", 1, "가"),
    ("HangulCharacterSequence", 2, "나"),
    ("HangulCharacterSequence", 3, "다"),
    ("HangulCharacterSequence", 14, "하"),
    ("ArabicAbjadCharacterSequence", 1, "أ"),
    ("ArabicAbjadCharacterSequence", 2, "ب"),
    ("ArabicAbjadCharacterSequence", 3, "ج"),
    ("ArabicAbjadCharacterSequence", 28, "غ"),
]


def test_the_four_sequences_are_registry_builtins():
    defaults = Registry.defaults()
    for name in SEQUENCE_NAMES:
        assert name in BUILTIN_SEQUENCE_SPECS
        assert defaults[name].name == name
        assert defaults[name].type == "CharacterSequence"


@pytest.mark.parametrize(
    "name,characters,direction",
    SEQUENCES,
    ids=SEQUENCE_NAMES,
)
def test_a_sequence_declares_and_renders_its_whole_table(
    name, characters, direction
):
    sequence = Registry.lookup(name)
    assert sequence is not None, f"{name} is a builtin"
    assert sequence.type == "CharacterSequence"
    assert sequence.properties["characters"] == characters
    assert sequence.properties["expansion_rule"] == "prepend_prefix"
    assert sequence.properties.get("char_direction") == direction
    positions = range(1, len(characters) + 1)
    assert [value_for(sequence, position) for position in positions] == (
        characters
    )


@pytest.mark.parametrize(
    "name,position,expected",
    POSITION_ORACLE,
    ids=[f"{name}@{position}" for name, position, _ in POSITION_ORACLE],
)
def test_the_core_position_oracle(name, position, expected):
    assert value_for(Registry.lookup(name), position) == expected


# --- through the engine ---


@contextmanager
def pure_walk():
    """The pure engine even in native mode: the delegation is opt-out
    through the NATIVE flag, so it is switched off for this run."""
    restored = kaleidl.NATIVE
    kaleidl.NATIVE = False
    try:
        yield
    finally:
        kaleidl.NATIVE = restored


def clause_tree(count):
    """A document of `count` sibling clauses under the document
    context."""
    root = Element(type="document", id="doc", context="Doc")
    for number in range(1, count + 1):
        root.add_child(Element(type="clause", id=f"c{number}"))
    return root


PROFILE = """
    LabelContext "Doc" {{
      name = "document"
    }}

    LabelTemplate "T" {{
      pattern = "{pattern}"
    }}

    Labeller "ClauseLabeller" {{
      id = "clause_labeller"
      sequence = ref:({sequence})
      context = ref:(Doc)
      type = "clause"
      template = ref:(T)
    }}
"""


def label_values(sequence, pattern, labels, count):
    """The label values a profile of one clause labeller — the given
    built-in sequence and template — derives for the clause tree."""
    with pure_walk():
        profile = load_lml(
            PROFILE.format(sequence=sequence, pattern=pattern)
        )
        engine = Engine(profile, labels=labels)
        labels_by_id = engine.label(clause_tree(count)).labels
    return [labels_by_id[f"c{number}"].value for number in range(1, count + 1)]


def test_the_engine_labels_clauses_through_a_select_expression():
    # The labeller's %n is the selector's $n: first is 1er, the rest are
    # 2e, 3e, 4e.
    assert label_values(
        "DecimalNumericSequence", "{fr_ordinal}",
        {"fr_ordinal": FRENCH_ORDINAL}, 4,
    ) == ["1er", "2e", "3e", "4e"]


@pytest.mark.parametrize(
    "sequence,expected",
    [
        ("KatakanaIrohaCharacterSequence", ["イ", "ロ", "ハ"]),
        ("KatakanaCharacterSequence", ["ア", "イ", "ウ"]),
        ("HangulCharacterSequence", ["가", "나", "다"]),
        ("ArabicAbjadCharacterSequence", ["أ", "ب", "ج"]),
    ],
    ids=SEQUENCE_NAMES,
)
def test_the_engine_labels_clauses_through_the_new_sequences(
    sequence, expected
):
    assert label_values(sequence, "%n", {}, 3) == expected


def test_internal_binding_keys_do_not_leak_and_backslash_quote_stays_literal():
    assert label_values(
        "DecimalNumericSequence", "{probe}",
        {"probe": r"{ $labels } / { $pattern } / \""}, 1,
    ) == [r"{$labels} / {$pattern} / \""]
