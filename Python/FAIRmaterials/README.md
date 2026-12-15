![FAIRmaterials](https://fairmaterials.readthedocs.io/en/latest/_static/logo.png)

<!-- docs-start -->

Small tools for working with **JSON-LD** files: add new instances, look things up, compare versions, validate against the ontology, and draw the graph in the same style as the MDS-Onto Visualizer available on <https://cwrusdle.bitbucket.io/>.

**Documentation:** <https://fairmaterials.readthedocs.io/>

## What it does

- **Add** a value to a node, or a separate node: `add`
- **Look things up:** read a value, list nodes, search by value, show a node's links: `get`, `list`, `find`, `links`
- **Compare** two versions of a file: `diff`
- **Validate** a file, optionally against MDS-Onto: `validate`
- **Draw** the graph as an interactive page or as a PNG, SVG or PDF picture: `plot`
- **Convert** a CSV of ontology classes into a Turtle file that follows MDS-Onto: `csv2ttl`

Your input file is never changed. Commands that change data write a new file.

## Installation

Python 3.12 or newer. From the project folder, preferably inside a virtual environment:

```bash
pip install .
```

Two optional extras add the PNG/SVG/PDF plots and the MDS-Onto lookup:

```bash
pip install ".[image]"
pip install ".[ontology]"
```

The core features need no other packages. See [Installation](https://fairmaterials.readthedocs.io/en/latest/installation.html) for what each extra needs and which features use the internet.

## Quick start

```bash
# Extracting the value from nodes
fairmaterials get ML-Ex-FAIRmat.jsonld SMILES
# [['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O']]

# Adding another instance of the SMILES class and check
fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO" UNITLESS out.jsonld
fairmaterials get out.jsonld SMILES
# [['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O', 'CCO']]
fairmaterials validate out.jsonld

# See what changed, and draw it
fairmaterials diff ML-Ex-FAIRmat.jsonld out.jsonld
fairmaterials plot out.jsonld view.png --values --compare=ML-Ex-FAIRmat.jsonld
```

The same from Python:

```python
import json
from FAIRmaterials import add_instance, get_value, validate_jsonld

# Extracting the value from nodes
print(get_value("ML-Ex-FAIRmat.jsonld", "SMILES"))      # ['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O']
print(get_value("ML-Ex-FAIRmat.jsonld", "InChIKey"))    # WDJHALXBUFZDSR-UHFFFAOYSA-N

# Adding another instance of the SMILES class and check
new = add_instance("ML-Ex-FAIRmat.jsonld", "SMILES", "CCO")
print(get_value(new, "SMILES"))                         # ['CC(=O)CC(=O)O', 'C(CC(=O)C)(=O)O', 'CCO']
json.dump(new, open("out.jsonld", "w"), indent=2)
print(validate_jsonld("out.jsonld"))
```

## Upgrading from earlier versions

FAIRmaterials 0.5.1 is a new tool with a different purpose. The 0.4.2.x releases provide the tool that turns FAIR CSV sheets into OWL and JSON-LD ontologies. To keep using that tool, install it with:

```bash
pip install "FAIRmaterials<0.5"
```

## Learn more

- [Quick start](https://fairmaterials.readthedocs.io/en/latest/quickstart.html) and [expected data format](https://fairmaterials.readthedocs.io/en/latest/data-format.html)
- [Command-line reference](https://fairmaterials.readthedocs.io/en/latest/command-line.html)
- [Python functions](https://fairmaterials.readthedocs.io/en/latest/python-functions.html)
- [Validation checks](https://fairmaterials.readthedocs.io/en/latest/validation.html)
- [Plotting](https://fairmaterials.readthedocs.io/en/latest/plotting.html)
- [CSV to Turtle](https://fairmaterials.readthedocs.io/en/latest/converter.html)
- [API reference](https://fairmaterials.readthedocs.io/en/latest/modules.html), generated from the docstrings

## Authors and license

Erika Barcelos (ebi14@case.edu), Roger H. French (rxf131@case.edu) and Henry Dirks (hmd66@case.edu), who also maintain the package.

Affiliation: MDS3 Center of Excellence, Case Western Reserve University.

Released under the [MIT License](https://opensource.org/license/mit).

The graph viewer written by `plot` for `.html` output is based on the MDS-Onto JSON-LD Graph Viewer (© 2026 MDS³ Center of Excellence, BSD 3-Clause License). It includes the vis-network and N3 libraries, which keep their own licenses.
