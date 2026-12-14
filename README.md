# CS-Local

**An open markup standard for the codes of United States local government.**

CS-Local is the format behind [code.communityscale.io](https://code.communityscale.io), where [CommunityScale](https://www.communityscale.com) publishes zoning bylaws and ordinances as linked pages beside a parcel map, with proposed amendments shown as redlines and every chapter downloadable as a Word file. [Browse the communities](https://code.communityscale.io/communities/) to see it at work, or open [Lowell's zoning ordinance](https://code.communityscale.io/lowell-ma/290/) and [its zoning map](https://code.communityscale.io/lowell-ma/map/): an excerpt of the same ordinance is this repository's worked example.

A code kept in a publisher's own format can be hard to take anywhere else. CS-Local is written down in full, with a validator anyone can run, so a code converted into it can be read, checked, and reused by any tool that follows the specification. It covers the zoning bylaws, ordinances, and regulations of cities, towns, counties, townships, boroughs, villages, authorities, and tribal governments.

CS-Local starts from [Akoma Ntoso](https://docs.oasis-open.org/legaldocml/akn-core/v1.0/akn-core-v1.0-part1-vocabulary.html), the OASIS standard for legal documents, and adds what Akoma Ntoso has no vocabulary for: which kind of government adopted a code and under what state law, which body can change each instrument, typed notes, reserved and repealed provisions, citation grammars declared rather than guessed, glossary entries scoped to the sections they govern, and schedule tables that say what they are. A CS-Local document with its extensions stripped is a valid Akoma Ntoso document.

## Read it on code.communityscale.io

- **[The specification](https://code.communityscale.io/ns/local/1.0/)**, at the address every CS-Local file names as its namespace, `https://code.communityscale.io/ns/local/1.0`. The same text is `cs-local-1.0.md` here.
- **[The element reference](https://code.communityscale.io/ns/local/1.0/reference/)**: every element, attribute, and vocabulary on one page, for someone implementing the format.
- **[The format in one page](https://code.communityscale.io/standard/)**, for someone deciding whether to trust a code kept in it.
- **[example.xml](https://code.communityscale.io/ns/local/1.0/example.xml)**, the worked example from Lowell, and **[profiles.yaml](https://code.communityscale.io/ns/local/1.0/profiles.yaml)**, the citation and numbering styles a document can declare.
- **[The state enabling acts](https://code.communityscale.io/enabling-legislation/)** that local codes are adopted under, published on the same site, starting with [Massachusetts](https://code.communityscale.io/us-ma/).

## What is here

| File | What it is |
|---|---|
| [`cs-local-1.0.md`](cs-local-1.0.md) | The specification, which argues for the design. [Read it on the site](https://code.communityscale.io/ns/local/1.0/). |
| [`elements.yaml`](elements.yaml) | Every element, attribute, and vocabulary CS-Local adds, as data. The [element reference](https://code.communityscale.io/ns/local/1.0/reference/) is generated from it, and so is the validator's vocabulary layer, so the two cannot disagree. |
| [`profiles.yaml`](profiles.yaml) | The citation grammars, enumeration ladders, and container ladders a document declares, with how much of the surveyed codes each covers. |
| [`validate_local.py`](validate_local.py) | The validator: four layers (structural, referential, instrumental, and vocabulary), exiting non-zero on any problem. |
| [`test_validate_local.py`](test_validate_local.py) | Its tests. |
| [`examples/`](examples/) | Three worked examples, each checked by the tests. |
| [`CHANGELOG.md`](CHANGELOG.md) | What changed in each version, and the version policy. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to propose a change. |

The examples:

- [`examples/lowell-ma.local.xml`](examples/lowell-ma.local.xml) is an excerpt of a real code, [Lowell, Massachusetts, Chapter 290 (Zoning)](https://code.communityscale.io/lowell-ma/290/), with its [use](https://code.communityscale.io/lowell-ma/290/#5.1), dimensional, [parking](https://code.communityscale.io/lowell-ma/290/#6.1), and accessory schedules as tables. Nothing in it is reworded. The whole ordinance is published on code.communityscale.io.
- [`examples/exampleton.local.xml`](examples/exampleton.local.xml) is a synthetic town that shows every part of the format in a few lines: two instruments of different kinds, typed notes, a repealed provision, a reserved range, scoped glossary entries, schedule tables, and a sixth rung below a section. Exampleton is not a real place.
- [`examples/appendix-a-structured-schedules.local.xml`](examples/appendix-a-structured-schedules.local.xml) shows the structured schedule of the specification's Appendix A, which was designed and set aside.

## Checking a document

```bash
pip install pyyaml
python validate_local.py examples/exampleton.local.xml
```

```
exampleton.local.xml
  eIds 30   entities 0   terms 2
  schedules 0   rows 0   cells 0   rows bound to a term 0/0
  structural: ok
  referential: ok
  instrumental: ok
  vocabulary: ok
```

`--quiet` prints only problems. The tests run with `pytest test_validate_local.py`.

## What publishers write today

The specification describes more than any one publisher uses. CommunityScale's working copies of the codes it converts held, on 2026-12-14, 142 documents for 104 communities (106 adopted texts and 36 proposed ones), 140 of them rooted in `<local:code>`, and 109 state enabling acts. Counting the documents that use each part:

- **Every one of the 140:** the jurisdiction, profile, instrument, adoption, adopting body, authority, procedure, and source (§§ 1, 2, and 10).
- **Some local codes:** glossary entries naming their term (81 documents), sections made for an article's own prose (73), tables without a header row (62), sections whose citations are not linked (38), category rows (20), glossary entries scoped to the sections they govern (17), cross-references between entries (14), adoption dates (10), schedule tables (7), and row addresses (5).
- **The state acts, not the local codes:** typed notes (source credits in 93 acts, editorial notes in 54, effective notes in 35), repealed and reserved provisions (45), reserved ranges (9), attachments (2), a sixth rung below a section (1), and the publisher's source identifiers (all 109).
- **None yet:** general references, disposition and derivation notes, a glossary entry marked as amended, a reference marked as pointing at a term, and the structured schedule and entity registry of Appendix A, which was set aside in favor of tables.

## Your community's code

CommunityScale converts local codes into CS-Local and publishes them on [code.communityscale.io](https://code.communityscale.io), where a community's staff can edit its code, draft amendments, and record their adoption, and residents can read the code beside the zoning map. To see what that looks like for your community, start at [code.communityscale.io](https://code.communityscale.io) or [communityscale.com](https://www.communityscale.com).

## License

The specification, the reference (`elements.yaml` and `profiles.yaml`), and the examples are licensed under the [Creative Commons Attribution 4.0 International License](LICENSE-SPEC). The validator and its tests are licensed under the [Apache License 2.0](LICENSE). The excerpt of Lowell's code is the text of a public law; the markup around it is CommunityScale's, under CC BY 4.0.

## Citing

See [`CITATION.cff`](CITATION.cff), or use the "Cite this repository" button on GitHub.
