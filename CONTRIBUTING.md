# Contributing to CS-Local

CS-Local changes when a real code needs something it cannot say. A proposal is strongest when it names the code: the government, the provision, and what the published text does that the format cannot hold. The specification's own sections each start from a count across surveyed codes for the same reason.

## Proposing a change

[Open an issue](https://github.com/CommunityScale/cs-local/issues) that gives:

- the code and provision that need the change, with a link to the published text (on [code.communityscale.io](https://code.communityscale.io) or wherever the community publishes it);
- what the format records today and what it loses;
- the smallest change that would record it, and whether it is additive (a minor version) or changes what an existing document means (a major version; see the version policy in `CHANGELOG.md`).

A change to the format comes with its parts together: the prose in `cs-local-1.0.md`, the entry in `elements.yaml`, an example that uses it, and, where it adds a rule, the rule in `validate_local.py` with a test.

## Checking your work

```bash
pip install pyyaml pytest
pytest test_validate_local.py
python validate_local.py examples/exampleton.local.xml
```

Every example must pass all four layers. The [element reference](https://code.communityscale.io/ns/local/1.0/reference/) is the quickest way to see what each `local:` element and attribute allows.

## Writing

Write the specification in plain sentences, one paragraph to a line. Use the Oxford comma and American spelling, and no em dashes. State what the evidence shows and no more: a count from a survey says which survey and when.

## Licensing of contributions

Contributions to the specification, the reference, and the examples are made under CC BY 4.0, and contributions to the validator and its tests under Apache 2.0, the licenses of the files they change.
