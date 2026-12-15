# Quick start

The examples use the file `ML-Ex-FAIRmat.jsonld`. Replace it with your own file.

## Extracting the value from nodes

`get` prints the value of every node of a class. The class name ignores capitalization and the prefix, but the whole name has to match.

```bash
# Extracting the value from nodes
fairmaterials get ML-Ex-FAIRmat.jsonld SMILES
# [['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O']]

fairmaterials get ML-Ex-FAIRmat.jsonld InChIKey
# ['WDJHALXBUFZDSR-UHFFFAOYSA-N']

# To see which node each value belongs to
fairmaterials list ML-Ex-FAIRmat.jsonld SMILES
# mds:SMILES.ml980047454  [mds:SMILES]  ['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O']
```

The SMILES node holds two values, so they appear together in one list. In Python, `get_value` does the same:

```python
from FAIRmaterials import get_value

print(get_value("ML-Ex-FAIRmat.jsonld", "SMILES"))      # ['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O']
print(get_value("ML-Ex-FAIRmat.jsonld", "InChIKey"))    # WDJHALXBUFZDSR-UHFFFAOYSA-N
```

## Adding a value, and checking it

```bash
# Adding another instance of the SMILES class and check
fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO" UNITLESS out.jsonld
# Added 'CCO' to mds:SMILES.ml980047454, which now has 3 values -> out.jsonld

fairmaterials get out.jsonld SMILES
# [['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O', 'CCO']]

fairmaterials validate out.jsonld
```

The value is added to the existing SMILES node. The original file is not changed: the result is written to `out.jsonld`.

## Seeing what changed, and drawing it

```bash
# See what changed (the SMILES node), then draw it
fairmaterials diff ML-Ex-FAIRmat.jsonld out.jsonld
fairmaterials plot out.jsonld view.html --values --compare=ML-Ex-FAIRmat.jsonld
```

## All of it in Python

```python
import json
from FAIRmaterials import add_instance, get_value, validate_jsonld, diff_jsonld, plot_jsonld

# Extracting the value from nodes
print(get_value("ML-Ex-FAIRmat.jsonld", "SMILES"))

# Adding another instance of the SMILES class and check
new = add_instance("ML-Ex-FAIRmat.jsonld", "SMILES", "CCO")
print(get_value(new, "SMILES"))                         # ['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O', 'CCO']
json.dump(new, open("out.jsonld", "w"), indent=2)

print(validate_jsonld("out.jsonld"))
print(diff_jsonld("ML-Ex-FAIRmat.jsonld", "out.jsonld"))
plot_jsonld("out.jsonld", "view.html", show_values=True, compare_to="ML-Ex-FAIRmat.jsonld")
```

## Typical workflow

```bash
# 1. add your new value to its node
fairmaterials add data.jsonld SMILES "CCO" UNITLESS data_v2.jsonld

# 2. check it, also against MDS-Onto
fairmaterials get data_v2.jsonld SMILES
fairmaterials validate data_v2.jsonld --ontology=MDS_Onto.ttl

# 3. review what you changed
fairmaterials diff data.jsonld data_v2.jsonld
fairmaterials plot data_v2.jsonld review.html --values --compare=data.jsonld
```

Every command is described in the [command-line reference](command-line.md), and every function in the [Python functions](python-functions.md) page.
