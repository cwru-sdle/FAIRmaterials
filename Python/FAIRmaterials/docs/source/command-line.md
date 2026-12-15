# Command-line reference

Every command starts with its name. A first word that is not a command gives an "Unknown command" error.

Flags can go anywhere after the command. Put quotes around values that contain special characters, such as SMILES strings with `(`, `)` or `=`.

## `add`: add a value to a node

```bash
fairmaterials add INPUT.jsonld CLASS_OR_ID VALUE [UNIT] [OUTPUT.jsonld] [--new-node] [--id=NEW_ID] [--ontology[=FILE.ttl]]
```

By default the value is **added to the existing node**, in its `qudt:value` list. This is how several values already sit together in one node, for example the two SMILES strings in the same SMILES node. A single value becomes a list, and the list grows with every value you add.

| Argument | Meaning |
|---|---|
| `INPUT.jsonld` | file to read. It is never changed |
| `CLASS_OR_ID` | the class when the file has one node of that class: `SMILES`, `smiles` and `mds:SMILES` all work. Capitalization and the prefix don't matter, but the whole class name has to match. If there are several nodes of the class, give the exact `@id` of the node instead. The class must already appear in the file |
| `VALUE` | the value to add |
| `UNIT` | optional. All values of a node share one unit, so it has to be the node's own unit. A different unit is refused, and `--new-node` gives a separate node for it |
| `OUTPUT.jsonld` | optional output name. Default `out.jsonld`. To use it you must also give a unit |
| `--new-node` | create a separate node instead of adding to the existing one. See [A separate node instead](#a-separate-node-instead) |
| `--id=NEW_ID` | the `@id` of the separate node, used exactly as typed. Giving an id also means `--new-node` |
| `--ontology` | for a separate node: take `skos:altLabel` and `skos:definition` from MDS-Onto (downloads it) |
| `--ontology=FILE.ttl` | same, from a local ontology file (faster) |

```bash
fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO"
# Added 'CCO' to mds:SMILES.ml980047454, which now has 3 values -> out.jsonld
```

What happens:

1. The value is added to the node's `qudt:value`. A value that is already there is not added twice, and the command says so.
2. The node's `prov:generatedAtTime` is set to now, the time of the change. This replaces the earlier time.
3. Nothing else changes: there is no new node and no new link. In `diff` the node shows as *changed*, and `plot --compare` colors it amber.

To add several values, run `add` again and use the output of the last run as the input of the next one. The output file may have the same name as the input:

```bash
fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO" UNITLESS out.jsonld
fairmaterials add out.jsonld           SMILES "CCN" UNITLESS out.jsonld
```

Starting again from the original file replaces `out.jsonld`, so only the last value would be in it.

### A separate node instead

Add `--new-node` (or `--id=...`) to create a separate node, for example when the value needs a different unit or should have its own identity:

```bash
fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO" UNITLESS out.jsonld --new-node
# Added mds:SMILES.ml980047454-2 (value 'CCO') -> out.jsonld
```

How the separate node is built:

1. The **first existing node** of the class is the template. Its `mds:row`, `dcterms:creator` and other class-level properties are copied.
2. The `@id` is the one you give with `--id`, or else `<class>.<row>`, with `-2`, `-3`, ... added if that id exists (`mds:SMILES.ml980047454-2`). An id that already exists is refused.
3. `qudt:value`, the unit and `prov:generatedAtTime` (now, UTC) are set.
4. Every node that points to the template (for example the Compound) also gets a link to the new node. In `diff` the node shows as *added*, and `plot --compare` colors it green.

## `get`: read a value

```bash
fairmaterials get INPUT.jsonld CLASS
```

Prints the `qudt:value` of every node of that class, as a list. The whole class name has to match, ignoring capitalization and the prefix: `inchikey` matches `mds:InChIKey`, but `smiles` does not find `CanonicalSMILES`, and `inchi` does not find `InChIKey`. The same matching is used by `list`, `links` and `add`.

```bash
fairmaterials get ML-Ex-FAIRmat.jsonld InChIKey
# ['WDJHALXBUFZDSR-UHFFFAOYSA-N']
```

## `show`: look up a class in MDS-Onto

```bash
fairmaterials show CLASS [--ontology=FILE.ttl]
```

Prints every property the ontology states for the class. Without `--ontology=FILE`, MDS-Onto is downloaded.

## `list`: list nodes

```bash
fairmaterials list INPUT.jsonld [TYPE]
```

One line per node: `id  [type]  value`. Without `TYPE`, lists every node.

## `find`: search by value

```bash
fairmaterials find INPUT.jsonld TEXT [--exact]
```

Finds nodes whose `qudt:value` contains `TEXT` (case-insensitive). With `--exact` the whole value must match. Prints `No match` if nothing is found.

## `links`: show connections by class

```bash
fairmaterials links INPUT.jsonld CLASS_OR_ID
```

Give a **class name** (`Compound`, `mds:Compound` or `compound`) to see the connections of every node of that class. An exact `@id` also works, for when you want one particular node among several of the same class.

```bash
fairmaterials links ML-Ex-FAIRmat.jsonld SMILES
```

```
mds:SMILES.ml980047454  [mds:SMILES]
  points to:
    --dcterms:creator--> https://orcid.org/0009-0008-8229-5776
    --qudt:hasUnit--> unit:UNITLESS
  pointed to by:
    mds:Compound.ml980047454  [mds:Compound] --cco:ont00001879-->
```

When several nodes match, each gets its own block. Targets that are nodes in the file are shown with their `[type]`.

## `diff`: compare two files

```bash
fairmaterials diff OLD.jsonld NEW.jsonld
```

```
added: 0
removed: 0
changed: 1
    mds:SMILES.ml980047454
new links: 0
removed links: 0
```

This is the result after adding a value to a node. A separate node (`add --new-node`) shows up under `added`, together with the new links that point to it, and its parent shows as changed.

Nodes are matched by `@id`. A node is "changed" when any property differs. A parent that gained a link counts as changed. Reordering a list does not.

## `validate`: check a file

```bash
fairmaterials validate INPUT.jsonld [--ontology[=FILE.ttl]]
```

Prints each issue and a summary. The exit code is `1` if there are errors and `0` otherwise, so scripts can stop on a failed check. See [Validation checks](validation.md#validation-checks).

## `plot`: draw the graph

```bash
fairmaterials plot INPUT.jsonld [OUTPUT.html] [flags]
```

Writes the graph to `OUTPUT`. The file extension decides the format:

| Extension | Result |
|---|---|
| `.html` (default `graph.html`) | the graph viewer with your file already open. Works offline: open it in a browser |
| `.png`, `.svg`, `.pdf` | a picture with the same colors. Needs `matplotlib` and `networkx` |

```bash
fairmaterials plot out.jsonld view.png --values
```

See [Plot options](plotting.md#plot-options-and-colors) for the flags.

## `csv2ttl`: convert a CSV to Turtle

```bash
fairmaterials csv2ttl INPUT.csv [OUTPUT.ttl] [--class-prefix=PREFIX] [--domain-prefix=PREFIX] [--lang=TAG] [--no-prefixes]
```

Converts a CSV of ontology classes into a Turtle file that follows MDS-Onto. Without `OUTPUT.ttl`, the file is named after the CSV (`classes.csv` gives `classes.ttl`).

```bash
fairmaterials csv2ttl classes.csv
# Wrote classes.ttl (2 classes)
```

If a required column is missing or the CSV is malformed, the command prints the problem and stops with exit code 1. See [CSV to Turtle](converter.md) for the columns, the rules and the options.
