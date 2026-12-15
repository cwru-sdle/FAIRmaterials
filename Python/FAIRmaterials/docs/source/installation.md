# Installation

## For users

```bash
pip install FAIRmaterials
```

The core tools use only the Python standard library. Two optional extras add more:

```bash
pip install "FAIRmaterials[image]"              # + PNG / SVG / PDF plots (matplotlib, networkx)
pip install "FAIRmaterials[ontology]"           # + MDS-Onto lookup and checks (FAIRLinked)
pip install "FAIRmaterials[image,ontology]"     # both
```

To install from a downloaded copy of the project instead, run `pip install .` in the folder that contains `pyproject.toml`.

Then the `fairmaterials` command is available whenever that environment is active:

```bash
fairmaterials
```

Running it with no arguments prints the list of commands.

## For development, with Poetry

The project is managed with [Poetry](https://python-poetry.org/). Create a virtual environment, install Poetry in it, and let Poetry install the project:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install poetry
poetry install                                  # the project, in editable mode, plus the dev tools
poetry install --extras "image ontology"        # also the optional packages
```

The first `poetry install` writes `poetry.lock`, which records the exact version of every package. Commit it. Use `poetry run` to run commands in the project's environment:

```bash
poetry run fairmaterials
poetry run pytest
```

To add a package, use Poetry and do not edit the dependency lines by hand, so that `poetry.lock` stays in step: `poetry add PACKAGE`, or `poetry add PACKAGE --group dev` for a tool such as a test or documentation package.

What each extra provides, and what needs internet access, is described under [Dependencies](#dependencies).

## Upgrading from earlier versions

FAIRmaterials 0.5.1 is a new tool with a different purpose. The 0.4.2.x releases provide the tool that turns FAIR CSV sheets into OWL and JSON-LD ontologies. To keep using that tool, install it with:

```bash
pip install "FAIRmaterials<0.5"
```

## Dependencies

The core features need **no third-party packages**: `add`, `get`, `list`, `find`, `links`, `diff`, `validate`, `csv2ttl` and the HTML `plot` use only Python's standard library. Everything else is optional and installed only if you ask for it.

### Python

Python 3.12 or newer. The package is developed and tested on Python 3.12, and the documentation tools in the `dev` group need it too.

### Optional packages

| Feature | Package | Extra |
|---|---|---|
| Take labels and definitions from MDS-Onto (`--ontology`, `ontology=`), the `show` command, the `unknown-class` check | `FAIRLinked` | `ontology` |
| Read a local ontology file (`--ontology=FILE.ttl`) | `rdflib` (a dependency of FAIRLinked) | `ontology` |
| Save the plot as `.png`, `.svg` or `.pdf` | `matplotlib` and `networkx` | `image` |

Install them with the extras shown under [Installation](#installation). If you use a feature whose package is missing, Python raises an `ImportError`. For the picture formats the message tells you what to install (`pip install matplotlib networkx`).

To see a plot inline without saving it (`output=None`), you also need a Jupyter notebook environment. The package does not install one.

### Internet access

| What | When it needs internet |
|---|---|
| `--ontology` and `show` | they download MDS-Onto, unless you pass a local file with `--ontology=FILE.ttl` |
| `pip install` and `poetry install` | they download packages from PyPI |

Every other command works offline. That includes the HTML graph viewer, which contains everything it needs, and plots saved as `.png`, `.svg` or `.pdf`.

### For development

The `dev` group in `pyproject.toml` holds `pytest`, `sphinx`, `myst-parser`, `furo` and `twine`, and `poetry install` installs it. See [Development](development.md#development).
