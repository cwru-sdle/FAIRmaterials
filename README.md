# FAIRmaterials

![FAIRmaterials](Python/FAIRmaterials/docs/source/_static/logo.png)

FAIRmaterials 0.5.1 is a Python package for working with materials data in MDS-Onto JSON-LD graphs. Use the `fairmaterials` command or the Python API to look up a measurement, add a value, compare two versions of a graph, or check a dataset against the ontology. You can also draw interactive graphs and convert a CSV of ontology classes to Turtle.

## Installation

Install or upgrade from PyPI with Python 3.12 or newer.

```bash
python -m pip install --upgrade FAIRmaterials
```

The core tools, including the interactive HTML viewer, use the Python standard library. Install the `image` extra for PNG, SVG, and PDF output, or `ontology` for MDS-Onto lookup and validation.

```bash
python -m pip install "FAIRmaterials[image]"
python -m pip install "FAIRmaterials[ontology]"
```

[PyPI release](https://pypi.org/project/FAIRmaterials/0.5.1/) · [Installation guide](Python/FAIRmaterials/docs/source/installation.md)

## Quick start

Save this graph as `sample.jsonld`. It connects a compound to its SMILES value.

```json
{
  "@context": {
    "mds": "https://cwrusdle.bitbucket.io/files/MDS_Onto/index-en.html#",
    "cco": "https://www.commoncoreontologies.org/",
    "qudt": "http://qudt.org/schema/qudt/",
    "unit": "https://qudt.org/vocab/unit/",
    "prov": "http://www.w3.org/ns/prov#"
  },
  "@graph": [
    {
      "@id": "mds:compound1", "@type": "mds:Compound",
      "cco:ont00001879": {"@id": "mds:smiles1"}
    },
    {
      "@id": "mds:smiles1", "@type": "mds:SMILES",
      "qudt:value": "CC(=O)CC(=O)O", "qudt:hasUnit": {"@id": "unit:UNITLESS"}
    }
  ]
}
```

Read the current value, write a second value to `updated.jsonld`, and validate the result.

```bash
fairmaterials get sample.jsonld SMILES
# ['CC(=O)CC(=O)O']

fairmaterials add sample.jsonld SMILES CCO UNITLESS updated.jsonld
fairmaterials get updated.jsonld SMILES
# [['CC(=O)CC(=O)O', 'CCO']]

fairmaterials validate updated.jsonld
# All checks passed
```

Compare the two files and open `changes.html` in a browser to see the changed node.

```bash
fairmaterials diff sample.jsonld updated.jsonld
fairmaterials plot updated.jsonld changes.html --values --compare=sample.jsonld
```

The Python API can make the same edit in memory.

```python
from FAIRmaterials import add_instance, get_value, validate_jsonld

updated = add_instance("sample.jsonld", "SMILES", "CCO")
print(get_value(updated, "SMILES"))  # ['CC(=O)CC(=O)O', 'CCO']
print(validate_jsonld(updated))      # []
```

## Command reference

| Task | Commands |
| --- | --- |
| Read values, list nodes, or find nodes by value | `get`, `list`, `find` |
| Inspect a node’s links or look up a class in MDS-Onto | `links`, `show` |
| Add a value or a node, then compare versions | `add`, `diff` |
| Check the graph or draw it | `validate`, `plot` |
| Convert a CSV of ontology classes to Turtle | `csv2ttl` |

[CLI reference](Python/FAIRmaterials/docs/source/command-line.md) · [Python functions](Python/FAIRmaterials/docs/source/python-functions.md) · [Validation checks](Python/FAIRmaterials/docs/source/validation.md) · [Plotting](Python/FAIRmaterials/docs/source/plotting.md) · [CSV to Turtle](Python/FAIRmaterials/docs/source/converter.md)

## R and earlier Python releases

For the FAIR CSV sheet workflow that generates OWL and JSON-LD ontologies, use the R package or install the legacy Python release with `python -m pip install "FAIRmaterials<0.5"`. [R package guide](R/FAIRmaterials/README.md) · [Legacy Python examples](https://github.com/cwru-sdle/FAIRmaterials/blob/v0.4.2.9/Python/FAIRmaterials/README.md)

## Authors and license

Erika Barcelos, Roger H. French, and Henry Dirks maintain the Python package at the MDS³ Center of Excellence, Case Western Reserve University. The Python package uses the MIT License. The bundled graph viewer and its libraries retain their own licenses. [Python license](Python/FAIRmaterials/LICENSE) · [Viewer credits](Python/FAIRmaterials/README.md#authors-and-license)

## Acknowledgment

This work was supported by the U.S. Department of Energy’s Office of Energy Efficiency and Renewable Energy (EERE) under Solar Energy Technologies Office (SETO) Agreement Numbers DE-EE0009353 and DE-EE0009347, Department of Energy (National Nuclear Security Administration) under Award Number DE-NA0004104 and Contract number B647887, and U.S. National Science Foundation Award under Award Number 2133576.

[Project contributors and affiliations](https://github.com/cwru-sdle/FAIRmaterials/blob/v0.4.2.9/README.md#acknowledgment)
