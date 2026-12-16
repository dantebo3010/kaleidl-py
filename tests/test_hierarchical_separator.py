"""The labeller's `hierarchical_separator` and the `%h` placeholder (MN
112 "Hierarchical paths"): a lettered part whose subclauses join with a
space and then chain with dots — "A", "A 1", "A 1.1", "A 2" (the mixed
ancestor join of kaleidl-ruby#28).

Mirror of the core's tests/hierarchical_separator.rs.
"""

from kaleidl import Engine, Element, ProfileLoader

PROFILE = """
schema: mn112/1
instances:
- name: PartStyle
  type: LabelStyle
  properties:
    name: Lettered parts with a spaced clause chain
    definition: A lettered-part scheme whose clause chain follows a space.
    labellers:
    - id:part_labeller
    - id:clause_labeller
    contexts:
    - ref: DocumentContext
    templates:
    - ref: PartTemplate
    - ref: ClauseTemplate
- name: DocumentContext
  type: LabelContext
  properties:
    name: document
- name: PartTemplate
  type: LabelTemplate
  properties:
    pattern: "%n"
- name: ClauseTemplate
  type: LabelTemplate
  properties:
    pattern: "%h"
- name: PartLabeller
  type: Labeller
  properties:
    id: part_labeller
    sequence:
      ref: AlphaUpperNumericSequence
    context:
      ref: DocumentContext
    type: part
    template:
    - ref: PartTemplate
    hierarchical_separator: " "
- name: ClauseLabeller
  type: Labeller
  properties:
    id: clause_labeller
    sequence:
      ref: DecimalNumericSequence
    context:
      ref: DocumentContext
    parent:
      ref: PartLabeller
    type: clause
    template:
    - ref: ClauseTemplate
"""


def node(type_, id_, children=None, context=None):
    return Element(
        type=type_, id=id_, context=context, children=children or []
    )


def run(profile_text: str):
    root = node("document", "doc", [
        node("part", "part_a", [
            node("clause", "a1", [
                node("clause", "a1a"),
                node("clause", "a1b"),
            ]),
            node("clause", "a2"),
        ]),
        node("part", "part_b", [node("clause", "b1")]),
    ], context="DocumentContext")
    profile = ProfileLoader.load_yaml(profile_text)
    return Engine(profile).label(root).labels


def test_a_lettered_part_joins_its_clause_chain_with_a_space_then_dots():
    labels = run(PROFILE)
    values = {key: label.value for key, label in labels.items()}
    assert values == {
        "part_a": "A",
        "a1": "A 1",
        "a1a": "A 1.1",
        "a1b": "A 1.2",
        "a2": "A 2",
        "part_b": "B",
        "b1": "B 1",
    }
    assert labels["a1a"].hierarchical == "A 1.1"


def test_the_separator_defaults_to_a_full_stop():
    labels = run(PROFILE.replace('hierarchical_separator: " "', ""))
    assert labels["a1"].value == "A.1"
    assert labels["a1a"].value == "A.1.1"
