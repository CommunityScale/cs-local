"""The vocabulary layer of validate_local.py, and the reference it is generated from.

The layer checks a CS-Local document against elements.yaml, so these tests build the smallest
documents that break each of its rules, and check that the reference is itself complete enough
to check against (every vocabulary an attribute names is declared)."""

from __future__ import annotations

import sys
from pathlib import Path
from xml.etree import ElementTree as ET

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import validate_local

LOCAL = validate_local.LOCAL
AKN = validate_local.AKN

# A complete code with one section, which passes every layer: the base each test breaks.
MINIMAL = f"""<local:code xmlns:local="{LOCAL}" xmlns="{AKN}">
  <local:jurisdiction>
    <local:place type="town" state="MA">Example</local:place>
    <local:enablingFramework>/us-ma/act/mgl</local:enablingFramework>
  </local:jurisdiction>
  <local:profile citation="article-section" enumeration="eastern-bracket" containers="chapter-article"/>
  <local:instrument type="bylaw" eId="chp_1">
    <body>
      <section eId="sec_1.1">{{section}}</section>
    </body>
  </local:instrument>
</local:code>"""

TABLE = """<content><table eId="sec_1.1__table_1" local:schedule="{kind}">
  <tr local:role="category"><th><p>Residential uses</p></th></tr>
  <tr local:row="use_1"><td><p>Dwelling</p></td></tr>
</table></content>"""


def vocabulary_problems(xml: str) -> list[str]:
    validator = validate_local.Validator(ET.fromstring(xml))
    return [message for layer, message in validator.run() if layer == "vocabulary"]


def test_the_minimal_code_passes_every_layer():
    assert validate_local.Validator(ET.fromstring(MINIMAL.format(section="<content><p/></content>"))).run() == []


@pytest.mark.parametrize("name", ["lowell-ma", "exampleton", "appendix-a-structured-schedules"])
def test_the_published_examples_pass_every_layer(name):
    root = ET.parse(HERE / "examples" / f"{name}.local.xml").getroot()
    assert validate_local.Validator(root).run() == []


def test_a_schedule_table_with_its_rows_passes():
    assert vocabulary_problems(MINIMAL.format(section=TABLE.format(kind="use"))) == []


def test_a_value_outside_a_closed_vocabulary_is_named():
    problems = vocabulary_problems(MINIMAL.format(section=TABLE.format(kind="sign")))
    assert len(problems) == 1
    assert "@local:schedule='sign'" in problems[0]


def test_an_undeclared_attribute_is_named():
    problems = vocabulary_problems(MINIMAL.format(section='<content><p local:colour="red"/></content>'))
    assert problems == ["p: @local:colour is not a CS-Local attribute"]


def test_an_undeclared_element_is_named():
    problems = vocabulary_problems(MINIMAL.format(section="<content><p/></content><local:widget/>"))
    assert problems == ["local:widget: <local:widget> is not a CS-Local element"]


def test_an_attribute_on_an_element_it_does_not_belong_to():
    problems = vocabulary_problems(MINIMAL.format(section='<content><p local:role="category"/></content>'))
    assert len(problems) == 1
    assert "@local:role may not sit on <p>" in problems[0]


def test_an_element_under_a_parent_it_does_not_allow():
    xml = MINIMAL.replace("<local:instrument ", "<local:place type=\"town\" state=\"MA\"/><local:instrument ", 1)
    problems = vocabulary_problems(xml.format(section="<content><p/></content>"))
    assert len(problems) == 1
    assert "<local:place> may not sit under <local:code>" in problems[0]


def test_a_missing_required_attribute_is_named():
    xml = MINIMAL.replace('<local:place type="town" state="MA">', '<local:place state="MA">')
    problems = vocabulary_problems(xml.format(section="<content><p/></content>"))
    assert problems == ["local:place: <local:place> lacks required @type"]


def test_a_note_under_any_hierarchical_element_is_allowed():
    note = "<local:editorialNote><p>Reserved.</p></local:editorialNote><content><p/></content>"
    assert vocabulary_problems(MINIMAL.format(section=note)) == []


def test_a_state_act_is_not_held_to_the_local_reference():
    act = f"""<akomaNtoso xmlns="{AKN}" xmlns:local="{LOCAL}"><act>
      <local:profile citation="rsmo-chapter-section"/>
    </act></akomaNtoso>"""
    assert vocabulary_problems(act) == []


def test_every_vocabulary_an_attribute_names_is_declared():
    elements, attributes, vocabularies = validate_local.reference()
    named = {
        attribute["vocabulary"]
        for spec in [*elements.values(), *attributes.values()]
        for attribute in spec.get("attributes") or []
        if attribute.get("vocabulary")
    }
    assert named - set(vocabularies) == set()


@pytest.mark.parametrize("grammar", ["article-section", "chapter-dotted", "arabic-dot", "roman-letter", "roman-dot"])
def test_the_grammars_communities_are_published_in_are_declared(grammar):
    """Each is the profile of a community on the code site (Aquinnah, Mashpee, Brookfield,
    Hanson, Weston), and its pages link citations by it."""
    _, _, vocabularies = validate_local.reference()
    assert grammar in {v["value"] for v in vocabularies["citation-grammar"]["values"]}
