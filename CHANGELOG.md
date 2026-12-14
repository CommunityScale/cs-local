# Changelog

## Version policy

A CS-Local version is MAJOR.MINOR. The namespace names the major version alone (`https://code.communityscale.io/ns/local/1.0` holds every 1.x), so a document written for 1.0 stays valid, with the same meaning, under every later 1.x.

- **A minor version** may add elements, attributes, vocabulary values, citation grammars, and validation rules that only apply to what it adds. It may not remove anything, make an optional attribute required, close an open vocabulary, or change what a valid 1.0 document means.
- **A major version** is any change a minor version may not make. It gets a new namespace (`/ns/local/2.0`), and the earlier one keeps resolving to its own specification.
- **Corrections** to the prose, the examples, or the validator that change no rule are made in place and listed here under the version they correct.

An element or attribute a minor version adds says so in `elements.yaml` (`since: "1.1"`), and the reference page shows it.

## 1.0 (2026-12-14, first release)

The first release of the format published as a draft at [`/ns/local/1.0`](https://code.communityscale.io/ns/local/1.0/), and the first published at [github.com/CommunityScale/cs-local](https://github.com/CommunityScale/cs-local). Against that draft:

- **Schedules are tables (§ 9).** A schedule is an Akoma Ntoso `<table>` in the section that publishes it, marked with `local:schedule`, `local:headerless`, `local:role`, and `local:row`. Every community's schedules have been written this way since 2026-11-09. The structured `<local:schedule>` element and the entity registry the draft described in §§ 9.1 to 9.5 are moved to Appendix A, "A structured schedule, designed and set aside", and listed in the [reference](https://code.communityscale.io/ns/local/1.0/reference/) as set aside: no community uses them, and keeping a structured copy beside each table meant two sources for one law.
- **The reference declares what publishers already write.** Nine attributes (`local:term`, `local:amended`, `local:kind`, `local:derivedFrom`, `local:noLinks`, and the four schedule-table attributes above), the `local:source` element, and five citation grammars (`article-section`, `chapter-dotted`, `arabic-dot`, `roman-letter`, and `roman-dot`) were written by CommunityScale's converter and missing from the draft's reference.
- **A fourth validation layer (§ 11).** The vocabulary layer checks every `local:` element and attribute against the reference: that it is declared, sits where the reference allows, carries what it requires, and takes only listed values from a closed vocabulary. It is generated from `elements.yaml`.
- **Worked examples.** An excerpt of [Lowell's Chapter 290](https://code.communityscale.io/lowell-ma/290/) (now [`example.xml`](https://code.communityscale.io/ns/local/1.0/example.xml) on the site) and a synthetic town, Exampleton, replace the draft's one fragment, which is kept as the example for Appendix A and no longer carries a real town's name or identifiers.
- **Licenses.** The specification, reference, and examples are under CC BY 4.0, and the validator under Apache 2.0.
