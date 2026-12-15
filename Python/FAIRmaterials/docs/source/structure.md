# Package structure

![Structure of the FAIRmaterials package: plot.py uses jsonld_manipulation.py, jsonld_manipulation.py uses ontology.py, and csv_to_ttl.py stands alone](_static/structure.svg)

In words:

- `jsonld_manipulation.py` holds the functions that work on JSON-LD: editing, querying, comparing and validating files.
- `plot.py` draws the graph. It uses `diff_jsonld` from `jsonld_manipulation.py` for the `--compare` highlighting.
- `csv_to_ttl.py` converts a CSV of ontology classes into Turtle. It stands alone and uses only the standard library, plus the table of Common Core Ontologies names in `cco_labels.json`.
- `ontology.py` looks classes up in MDS-Onto. `jsonld_manipulation.py` uses it when you pass `--ontology`. It is the only module that needs the optional FAIRLinked / `rdflib` dependency.

Dependencies point one way (`plot` -> `jsonld_manipulation` -> `ontology`), so there are no circular imports. `csv_to_ttl` does not use the other modules.
