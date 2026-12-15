# Python functions

This page shows how to use each function, with examples. The complete signatures and docstrings are in the [API reference](modules.rst).

All functions that take a `jsonld` argument accept a **file path** or an already-loaded **dict**.

## Editing

### `add_instance(jsonld, class_type, value, unit=None, ontology=None, node_id=None, new_node=False) -> dict`

Adds `value` to the JSON-LD and returns a new dict. Nothing is written to disk. Save it yourself:

```python
out = add_instance("data.jsonld", "SMILES", "CCO", unit="UNITLESS")
json.dump(out, open("out.jsonld", "w"), indent=2)
```

By default the value is **added to the existing node**, in its `qudt:value` list: a single value becomes a list, and a value that is already there is not added twice. The node's `prov:generatedAtTime` is set to now.

`class_type` is the class (`"SMILES"`, `"smiles"` and `"mds:SMILES"` all work) when the file has one node of that class, or the exact `@id` of a node when there are several. Raises `ValueError`, listing the classes in the file, if there is no node of that class, or if the name matches two classes with different prefixes. Raises `ValueError` listing the ids if the class has several nodes, and `ValueError` if `unit` differs from the node's unit, because all values of a node share one unit.

`new_node=True` creates a **separate node** instead: a copy of the first node of the class with the new value, linked from every node that points to the original. These options belong to a separate node:

- `node_id`: the `@id` of the new node, used exactly as given. `None` generates one. Giving it also means `new_node=True`. Raises `ValueError` if the id already exists.
- `ontology`: `None` (copy `altLabel` and `definition` from the existing node), `True` (download MDS-Onto), a file path, or a loaded `rdflib.Graph`. When adding many nodes, load the graph once with `get_ontology()` and pass it each time. Using it without `new_node=True` raises `ValueError`.

## Querying

| Function | Returns |
|---|---|
| `get_value(jsonld, name, all=False)` | value of the first node of that class, or a list of all values with `all=True`. Raises `ValueError` listing the known types if none match |
| `list_nodes(jsonld, name=None)` | list of node dicts, all or one type |
| `find_nodes(jsonld, text, exact=False, key="qudt:value")` | list of node dicts whose `key` contains (or equals) `text` |
| `links(jsonld, name)` | `{node_id: {"out": [(predicate, target), ...], "in": [(source, predicate), ...]}}`, one entry per node whose class (or exact `@id`) matches `name`. Raises `ValueError` if nothing matches |

```python
for node in find_nodes("out.jsonld", "cco", exact=False):
    print(node["@id"])

links("out.jsonld", "Compound")["mds:Compound.ml980047454"]["out"]   # by class
links("out.jsonld", "mds:Compound.ml980047454")                    # or by exact @id
```

## Comparing

### `diff_jsonld(old, new) -> dict`

```python
{
  "added":         [],
  "removed":       [],
  "changed":       ["mds:SMILES.ml980047454"],
  "added_links":   [],
  "removed_links": [],
}
```

This is the result after adding a value to a node. After adding a separate node with `new_node=True`, `added` lists that node, `added_links` lists the link from its parent, and the parent is under `changed`.

## Validating

### `validate_jsonld(jsonld, ontology=None, units=None) -> list`

Returns a list of issues, errors first. An empty list means everything passed.

```python
{"level": "error", "check": "dangling-link", "node": "mds:Compound.x",
 "message": "cco:ont00001879 points to 'mds:Ghost.x', which is not in the file"}
```

```python
issues = validate_jsonld("out.jsonld", ontology="MDS_Onto.ttl", units=["UNITLESS", "DEG_C"])
errors = [i for i in issues if i["level"] == "error"]
```

## Ontology

| Function | Returns |
|---|---|
| `get_ontology(source=None)` | an `rdflib.Graph`. `None`/`True` downloads MDS-Onto via FAIRLinked, a string reads that file, a `Graph` is returned as is |
| `class_properties(class_type, ontology=None)` | `{predicate IRI: [values]}` for the class. Matches on the class name only. Raises `ValueError` if not found |

## Plotting

### `plot_jsonld(jsonld, output="graph.html", show_values=False, show_unit=False, edge_labels=True, full_id=False, hide_blank=False, theme="red", compare_to=None, title=None) -> str`

Writes the file and returns its path. With `output=None` nothing is written: it returns the PNG as data (`PlotImage`, a `bytes` subclass), which a Jupyter notebook shows inline when it is the last line of a cell. The extension of `output` picks the format: `.html` for the graph viewer with your file already open (the options are only its starting state), `.png`, `.svg` or `.pdf` for a picture (needs `matplotlib` and `networkx`). `title` is the name shown in the viewer's top bar.

## Converting

### `csv_to_ttl(source, output=None, class_prefix="mds:", domain_prefix="mdsdom:", lang_tag="@en", include_prefixes=True) -> str`

Converts a CSV of ontology classes into Turtle that follows MDS-Onto and returns the Turtle text. `source` is a file path, the CSV text itself, a list of dicts or a pandas DataFrame. With `output`, the text is also written to that file. Raises `ValueError` for a missing required column or a malformed CSV.

```python
from FAIRmaterials import csv_to_ttl

ttl = csv_to_ttl("classes.csv", "classes.ttl")
ttl = csv_to_ttl(dataframe, include_prefixes=False)
```

The columns, rules and options are described in [CSV to Turtle](converter.md).
