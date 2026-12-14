"""Check a CS-Local document against the four validation layers of the specification.

`cs-local-1.0.md` § 11 lists four layers, and a spec whose rules nothing runs is a
spec that drifts from its own examples. This is the runnable form of that section, written
so the worked example's validity is demonstrated rather than claimed.

    Structural   every hierarchical element has an eId; no duplicate eIds
    Referential  every internal reference resolves: refs, refersTo, a definition's declared
                 reach (@local:scope, § 7), and in schedules the entity, symbol, dimension,
                 footnote and provision references of § 9
    Instrumental every instrument declares a type; non-primary instruments declare an
                 authority; every footnote declares an effect; every overlay declares what
                 it does and where its text is
    Vocabulary   (documents rooted in local:code, not the state acts)
                 every local: element and attribute is one elements.yaml declares, each
                 element sits under a parent it allows, carries its required attributes,
                 and every value of a closed vocabulary is one the vocabulary lists

The vocabulary layer is generated from elements.yaml, the reference the published element
page is built from, so the page and the check cannot disagree. It needs PyYAML.

The referential layer is where § 9 earns its keep, so it is the layer with the most rules.
Two of them are scoped deliberately and the difference matters: **footnote markers are
checked for uniqueness within one schedule and resolved only within that schedule**, because
93% of codes with two or more footnoted matrices reuse a marker across them, while **eIds
are unique document-wide** like every other eId.

Exit status is non-zero if any layer reports a problem, so this can gate a build.

Usage:
    python validate_local.py examples/exampleton.local.xml
    python validate_local.py examples/lowell-ma.local.xml --quiet

The specification and this validator are published at https://github.com/CommunityScale/cs-local.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from functools import cache
from pathlib import Path
from xml.etree import ElementTree as ET

LAYERS = ("structural", "referential", "instrumental", "vocabulary")
ELEMENTS_YAML = Path(__file__).with_name("elements.yaml")

AKN = "http://docs.oasis-open.org/legaldocml/ns/akn/3.0"
LOCAL = "https://code.communityscale.io/ns/local/1.0"

# Elements that must carry an eId to be addressable, which is what a comment anchors to.
HIERARCHY = {
    "chapter",
    "article",
    "part",
    "division",
    "section",
    "subsection",
    "paragraph",
    "subparagraph",
    "point",
    "hcontainer",
}
FOOTNOTE_EFFECTS = {"clarifies", "conditions", "varies"}
OUTCOMES = {"permitted", "accessory", "approval", "prohibited", "not-applicable", "see"}
OVERLAY_RELATIONS = {"supplements", "restricts", "replaces"}
PRIMARY_INSTRUMENTS = {"ordinance", "bylaw", "charter"}


def refs(value: str | None) -> list[str]:
    """Reference attributes are whitespace-separated lists of #-prefixed eIds."""
    return [item.lstrip("#") for item in (value or "").split()]


class Validator:
    def __init__(self, root: ET.Element) -> None:
        self.root = root
        self.problems: list[tuple[str, str]] = []
        self.eids = {el.get("eId") for el in root.iter() if el.get("eId")}
        self.entities = {e.get("eId") for e in root.iter(f"{{{LOCAL}}}entity")}
        self.terms = {d.get("refersTo", "").lstrip("#") for d in root.iter(f"{{{AKN}}}def")}
        self.organizations = {o.get("eId") for o in root.iter(f"{{{AKN}}}TLCOrganization")}
        self.counts: Counter[str] = Counter()

    def fail(self, layer: str, message: str) -> None:
        self.problems.append((layer, message))

    # -- layer 1 ---------------------------------------------------------------------------

    def structural(self) -> None:
        seen: Counter[str] = Counter()
        for el in self.root.iter():
            name = el.tag.rsplit("}", 1)[-1]
            if el.get("eId"):
                seen[el.get("eId")] += 1
            elif name in HIERARCHY and el.tag.startswith(f"{{{AKN}}}"):
                self.fail("structural", f"<{name}> has no eId")
        for eid, count in seen.items():
            if count > 1:
                self.fail("structural", f"duplicate eId {eid!r} ({count} elements)")
        self.counts["eIds"] = len(seen)

        # The ladder is not skipped: a provision on it, held directly by another on it, is
        # the next rung down. A subsection inside an article, or a subsection holding
        # subsections, says something its numbers do not.
        ladder = ["chapter", "article", "section", "subsection", "paragraph", "subparagraph",
                  "point", "indent", "clause", "subclause"]
        for el in self.root.iter():
            outer = el.tag.rsplit("}", 1)[-1]
            if outer not in ladder:
                continue
            for kid in el:
                inner = kid.tag.rsplit("}", 1)[-1]
                if inner in ladder and ladder.index(inner) != ladder.index(outer) + 1:
                    self.fail("structural", f"{kid.get('eId') or inner}: a <{inner}> directly inside "
                                            + f"a <{outer}> skips or repeats a rung")

        # Akoma Ntoso gives a provision one chapeau, one body of text and one wrap-up. A
        # second `<content>` is not a second kind of thing: it is the first one split, and
        # every reader of the tree (the editor, the compiler, the redline) would have to know.
        for el in self.root.iter():
            kids = Counter(k.tag.rsplit("}", 1)[-1] for k in el)
            for wrapper in ("intro", "content", "wrapUp"):
                if kids[wrapper] > 1:
                    self.fail("structural", f"{el.get('eId') or el.tag.rsplit('}', 1)[-1]}: "
                                            + f"{kids[wrapper]} <{wrapper}> elements; a provision has one")

        # A table cell holds its words in paragraphs, and an empty cell holds an empty one. A
        # cell with none is ambiguous to the redline: a paragraph given to it reads as a cell
        # the amendment added, and the adopted text loses a column (review of 2026-11-09).
        def cells(node: ET.Element, holder: str) -> None:
            for kid in node:
                if kid.tag in (f"{{{AKN}}}td", f"{{{AKN}}}th") and kid.find(f"{{{AKN}}}p") is None:
                    self.fail("structural", f"{holder}: a table cell holds no <p>; an empty cell holds <p/>")
                cells(kid, kid.get("eId") or holder)

        cells(self.root, "the document")

        # § 3.1: the rungs below Akoma Ntoso's fifth carry their own depth, because the
        # element name no longer fixes it. A depth of five or less would mean an AKN element
        # exists for that rung and should have been used.
        for el in self.root.iter(f"{{{AKN}}}hcontainer"):
            if el.get("name") != "level":
                continue
            self.counts["overflow rungs"] += 1
            depth = el.get(f"{{{LOCAL}}}depth")
            if depth is None:
                self.fail(
                    "structural",
                    f'{el.get("eId")}: <hcontainer name="level"> declares no @local:depth',
                )
            elif not depth.isdigit() or int(depth) <= 5:
                self.fail(
                    "structural",
                    f"{el.get('eId')}: @local:depth={depth!r} is not a rung below AKN's fifth",
                )

    # -- layer 2 ---------------------------------------------------------------------------

    def referential(self) -> None:
        for ref in self.root.iter(f"{{{AKN}}}ref"):
            target = (ref.get("href") or "").lstrip("#")
            # An href may be an external citation (/us-ma/act/mgl/40A) rather than an eId.
            if target and not target.startswith(("/", "http")) and target not in self.eids:
                self.fail("referential", f"<ref href> -> {target!r} unresolved")

        for entity in self.root.iter(f"{{{LOCAL}}}entity"):
            eid = entity.get("eId")
            for attr in ("governedBy", "established"):
                for target in refs(entity.get(attr)):
                    if target not in self.eids:
                        self.fail("referential", f"entity {eid} @{attr} -> {target!r} unresolved")
            for target in refs(entity.get("over")):
                if target not in self.entities:
                    self.fail("referential", f"entity {eid} @over -> {target!r} is not an entity")

        # A glossary entry that declares its own reach (§ 7) names the sections it governs, and
        # only an entry declares one: a reach on anything else would be read by nothing.
        sections = {s.get("eId") for s in self.root.iter(f"{{{AKN}}}section") if s.get("eId")}
        for el in self.root.iter():
            eid = el.get("eId") or el.tag.rsplit("}", 1)[-1]
            entry = el.tag == f"{{{AKN}}}hcontainer" and el.get("name") == "definition"
            for attr in ("scope", "crossReference"):
                if el.get(f"{{{LOCAL}}}{attr}") is not None and not entry:
                    self.fail("referential", f"{eid}: @local:{attr} is only for a definition")
            scope = el.get(f"{{{LOCAL}}}scope")
            if scope is not None:
                self.counts["scoped definitions"] += 1
                if not refs(scope):
                    self.fail("referential", f"{eid}: @local:scope names no section")
                for target in refs(scope):
                    if target not in sections:
                        self.fail("referential", f"{eid}: @local:scope -> {target!r} is not a section")
            pointer = el.get(f"{{{LOCAL}}}crossReference")
            if pointer is not None and pointer != "true":
                self.fail("referential", f"{eid}: @local:crossReference={pointer!r} is not true")

        for schedule in self.root.iter(f"{{{LOCAL}}}schedule"):
            self.schedule(schedule)

    def schedule(self, schedule: ET.Element) -> None:
        sid = schedule.get("eId") or "(unnamed schedule)"
        self.counts["schedules"] += 1

        legend = {s.get("code") for s in schedule.iter(f"{{{LOCAL}}}symbol")}
        dimensions = {d.get("key") for d in schedule.iter(f"{{{LOCAL}}}dimension")}
        columns = {c.get("key") for c in schedule.iter(f"{{{LOCAL}}}column")}
        # Markers are schedule-scoped: uniqueness is checked here and nowhere else.
        markers = [f.get("marker") for f in schedule.findall(f"{{{LOCAL}}}footnote")]
        duplicated = [m for m, n in Counter(markers).items() if n > 1]
        for marker in duplicated:
            self.fail("referential", f"{sid}: marker {marker!r} declared more than once")

        for el in schedule.iter():
            for marker in refs(el.get("footnote")):
                if marker not in markers:
                    self.fail(
                        "referential",
                        f"{sid}: footnote {marker!r} is not declared in this schedule",
                    )
            for target in refs(el.get("entity")):
                if target not in self.entities:
                    self.fail("referential", f"{sid}: @entity -> {target!r} unresolved")
            symbol = el.get("symbol")
            if symbol and symbol not in legend:
                self.fail("referential", f"{sid}: symbol {symbol!r} is not in this legend")
            dim = el.get("dim")
            if dim and dim not in dimensions:
                self.fail("referential", f"{sid}: dim {dim!r} is not declared")
            col = el.get("col")
            if col and col not in columns:
                self.fail("referential", f"{sid}: col {col!r} is not declared")
            for attr in ("see", "source"):
                for target in refs(el.get(attr)):
                    if target not in self.eids:
                        self.fail("referential", f"{sid}: @{attr} -> {target!r} unresolved")

        for row in schedule.iter(f"{{{LOCAL}}}row"):
            self.counts["rows"] += 1
            target = refs(row.get("refersTo"))
            if not target:
                continue
            self.counts["rows bound to a term"] += 1
            if target[0] not in self.terms:
                self.fail(
                    "referential",
                    f"{sid}: row @refersTo -> {target[0]!r} is not a defined term",
                )
        self.counts["cells"] += len(list(schedule.iter(f"{{{LOCAL}}}cell")))

    # -- layer 3 ---------------------------------------------------------------------------

    def instrumental(self) -> None:
        for instrument in self.root.iter(f"{{{LOCAL}}}instrument"):
            eid = instrument.get("eId") or "(unnamed instrument)"
            kind = instrument.get("type")
            if not kind:
                self.fail("instrumental", f"instrument {eid} declares no @type")
            adoption = instrument.find(f"{{{LOCAL}}}adoption")
            if kind and kind not in PRIMARY_INSTRUMENTS and (
                adoption is None or adoption.find(f"{{{LOCAL}}}authority") is None
            ):
                self.fail(
                    "instrumental",
                    f"instrument {eid} is a {kind} and declares no enabling authority",
                )
            if adoption is not None:
                body = adoption.find(f"{{{LOCAL}}}body")
                if body is not None and not body.get("role"):
                    self.fail("instrumental", f"instrument {eid}: adopting body has no @role")

        # § 6.1: a provision may stand for a span of numbers, but only coherently.
        for el in self.root.iter():
            first = el.get(f"{{{LOCAL}}}coversFrom")
            last = el.get(f"{{{LOCAL}}}coversTo")
            if first is None and last is None:
                continue
            eid = el.get("eId") or f"<{el.tag.rsplit('}', 1)[-1]}>"
            self.counts["ranges"] += 1
            if first is None or last is None:
                self.fail(
                    "instrumental",
                    f"{eid}: declares only one end of a range; coversFrom and coversTo go together",
                )
                continue
            if not el.get(f"{{{LOCAL}}}disposition"):
                self.fail(
                    "instrumental",
                    f"{eid}: stands for {first}—{last} but declares no @local:disposition, "
                    + "so the span asserts nothing",
                )
            # Grammar-agnostic ordering check: compare the trailing numbers when both ends
            # have the same shape, which covers every grammar in profiles.yaml.
            a = re.findall(r"\d+", first)
            b = re.findall(r"\d+", last)
            if len(a) == len(b) and a and [int(x) for x in a] > [int(x) for x in b]:
                self.fail("instrumental", f"{eid}: range {first}—{last} runs backwards")

        for entity in self.root.iter(f"{{{LOCAL}}}entity"):
            if entity.get("class") != "overlay":
                continue
            eid = entity.get("eId")
            relation = entity.get("relation")
            if relation not in OVERLAY_RELATIONS:
                self.fail(
                    "instrumental",
                    f"overlay {eid} declares @relation={relation!r}, "
                    + f"not one of {sorted(OVERLAY_RELATIONS)}",
                )
            if not entity.get("governedBy"):
                self.fail(
                    "instrumental",
                    f"overlay {eid} declares no @governedBy, so its text cannot be found",
                )

        for schedule in self.root.iter(f"{{{LOCAL}}}schedule"):
            sid = schedule.get("eId") or "(unnamed schedule)"
            source = refs(schedule.get("source"))
            inline = False
            if source:
                for el in self.root.iter():
                    if el.get("eId") == source[0] and el.find(f".//{{{AKN}}}table") is not None:
                        inline = True
                        break
            if not inline and schedule.find(f"{{{LOCAL}}}provenance") is None:
                self.fail(
                    "instrumental",
                    f"{sid}: no inline table at its source and no <local:provenance>, "
                    + "so where its rules came from is unrecorded",
                )
            for footnote in schedule.iter(f"{{{LOCAL}}}footnote"):
                effect = footnote.get("effect")
                if effect not in FOOTNOTE_EFFECTS:
                    self.fail(
                        "instrumental",
                        f"{sid}: footnote {footnote.get('marker')!r} declares "
                        + f"@effect={effect!r}, not one of {sorted(FOOTNOTE_EFFECTS)}",
                    )
            for symbol in schedule.iter(f"{{{LOCAL}}}symbol"):
                outcome = symbol.get("outcome")
                if outcome not in OUTCOMES:
                    self.fail(
                        "instrumental",
                        f"{sid}: symbol {symbol.get('code')!r} declares "
                        + f"@outcome={outcome!r}, not one of {sorted(OUTCOMES)}",
                    )
                approver = symbol.get("approver")
                if outcome == "approval" and not approver:
                    self.fail(
                        "instrumental",
                        f"{sid}: symbol {symbol.get('code')!r} is an approval outcome "
                        + "but names no @approver",
                    )
                if approver and approver.lstrip("#") not in self.organizations:
                    self.fail(
                        "instrumental",
                        f"{sid}: @approver -> {approver!r} is not a declared organization",
                    )

    def vocabulary(self) -> None:
        """Every local: element and attribute against elements.yaml: known, under a parent it
        allows, with its required attributes, and with closed values drawn from their list.
        Only for a CS-Local document, rooted in local:code: a state act that borrows CS-Local's
        apparatus (build_statute.py) is an Akoma Ntoso act, with citation grammars and events
        of its own that the reference does not list."""
        if self.root.tag != f"{{{LOCAL}}}code":
            return
        elements, attributes, vocabularies = reference()
        parent_of = {child: parent for parent in self.root.iter() for child in parent}

        def name(node: ET.Element | None) -> str:
            if node is None:
                return "(document root)"
            ns, _, local = node.tag[1:].partition("}") if node.tag.startswith("{") else ("", "", node.tag)
            return f"local:{local}" if ns == LOCAL else local

        def fits(holder: ET.Element | None, allowed: list[str] | None) -> bool:
            """Whether an element or attribute may sit on or under `holder`. elements.yaml
            names a parent three ways: by name, as `name[@attr="value"]`, and in words for
            any Akoma Ntoso hierarchical element (which is also what holds a schedule)."""
            if not allowed:
                return True
            for want in allowed:
                if want == "(document root)":
                    if holder is None:
                        return True
                elif holder is None:
                    continue
                elif "hierarchical" in want or want == "the provision that publishes the rule":
                    if holder.tag.startswith(f"{{{AKN}}}") and name(holder) in HIERARCHY:
                        return True
                elif (m := re.fullmatch(r'([\w:]+)\[@(\w+)="([^"]*)"\]', want)):
                    if name(holder) == m[1] and holder.get(m[2]) == m[3]:
                        return True
                elif name(holder) == want:
                    return True
            return False

        def closed_values(attribute: dict) -> set[str] | None:
            if attribute.get("values"):
                return {str(v) for v in attribute["values"]}
            vocab = vocabularies.get(attribute.get("vocabulary") or "")
            if vocab and not vocab.get("open"):
                return {str(v["value"]) for v in vocab["values"]}
            return None

        def check_value(where: str, attr: str, value: str, attribute: dict) -> None:
            allowed = closed_values(attribute)
            if allowed is None:
                return
            for item in value.split() if attribute.get("list") else [value]:
                if item not in allowed:
                    self.fail("vocabulary", f"{where}: @{attr}={item!r} is not one of {sorted(allowed)}")

        for node in self.root.iter():
            tag = name(node)
            where = node.get("eId") or tag
            # Attributes in the local: namespace, on any element, AKN's included (@local:depth).
            for key, value in node.attrib.items():
                if key.startswith(f"{{{LOCAL}}}"):
                    attr = "local:" + key.split("}", 1)[1]
                    spec = attributes.get(attr)
                    if spec is None:
                        self.fail("vocabulary", f"{where}: @{attr} is not a CS-Local attribute")
                        continue
                    check_value(where, attr, value, spec)
                    if not fits(node, spec.get("parents")):
                        self.fail("vocabulary", f"{where}: @{attr} may not sit on <{tag}> "
                                  + f"(allowed: {', '.join(spec['parents'])})")
            if not tag.startswith("local:"):
                continue
            spec = elements.get(tag)
            if spec is None:
                self.fail("vocabulary", f"{where}: <{tag}> is not a CS-Local element")
                continue
            parent = name(parent_of.get(node))
            if not fits(parent_of.get(node), spec.get("parents")):
                self.fail("vocabulary", f"{where}: <{tag}> may not sit under <{parent}> "
                          + f"(allowed: {', '.join(spec['parents'])})")
            for attribute in spec.get("attributes") or []:
                attr = attribute["name"]
                value = node.get(attr)
                if value is None:
                    if attribute.get("required") is True:
                        self.fail("vocabulary", f"{where}: <{tag}> lacks required @{attr}")
                    continue
                check_value(where, attr, value, attribute)

    def run(self) -> list[tuple[str, str]]:
        self.structural()
        self.referential()
        self.instrumental()
        self.vocabulary()
        return self.problems


@cache
def reference() -> tuple[dict[str, dict], dict[str, dict], dict[str, dict]]:
    """elements.yaml as three lookups: elements by name, the local: attributes that sit on AKN
    elements (the entries named "@local:..."), and vocabularies by id."""
    import yaml  # only this layer needs it

    data = yaml.safe_load(ELEMENTS_YAML.read_text(encoding="utf-8"))
    elements: dict[str, dict] = {}
    attributes: dict[str, dict] = {}
    for entry in data["elements"]:
        if entry["name"].startswith("@"):
            attributes[entry["name"][1:]] = {**(entry.get("attributes") or [{}])[0], **entry}
        else:
            elements[entry["name"]] = entry
    return elements, attributes, {v["id"]: v for v in data.get("vocabularies") or []}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("input", type=Path)
    ap.add_argument("--quiet", action="store_true", help="print only problems")
    args = ap.parse_args()

    root = ET.parse(args.input).getroot()
    validator = Validator(root)
    problems = validator.run()

    if not args.quiet:
        counts = validator.counts
        print(f"{args.input.name}")
        print(
            f"  eIds {counts['eIds']}   entities {len(validator.entities)}   "
            + f"terms {len(validator.terms)}"
        )
        print(
            f"  schedules {counts['schedules']}   rows {counts['rows']}   "
            + f"cells {counts['cells']}   "
            + f"rows bound to a term {counts['rows bound to a term']}/{counts['rows']}"
        )

    by_layer: Counter[str] = Counter(layer for layer, _ in problems)
    for layer in LAYERS:
        found = [m for lay, m in problems if lay == layer]
        if found:
            print(f"  {layer}: {len(found)} problem{'s' if len(found) > 1 else ''}")
            for message in found:
                print(f"    {message}")
        elif not args.quiet:
            print(f"  {layer}: ok")

    if problems:
        print(f"\n{sum(by_layer.values())} problems", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
