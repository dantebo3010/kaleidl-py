"""Quickstart: load a profile, build a content tree, print its labels.

Run from the repository root:  python examples/quickstart.py
"""

from pathlib import Path

from kaleidl import Engine, Element, load_profile

PROFILE = Path(__file__).resolve().parent.parent / "vectors/profiles/iso_iec_label_style.yaml"

# A profile says how your documents count — YAML here, or .lml.
profile = load_profile(str(PROFILE))

# An element carrying a `context` declares where a labeling scope
# starts; descendants inherit the nearest one.
tree = Element(
    type="document",
    id="doc",
    context="DocumentContext",
    children=[
        Element(
            type="clause",
            id="scope",
            context="ClauseContext",
            children=[Element(type="subclause", id="general", context="ClauseContext")],
        ),
    ],
)

labels = Engine(profile).label(tree).result.labels_by_element_id()
print(labels["scope"].value, "|", labels["scope"].reference)
print(labels["general"].value, "|", labels["general"].reference)
