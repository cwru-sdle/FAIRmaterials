# Development

## Layout

```
Python/FAIRmaterials/
├── pyproject.toml              # name, version, dependencies, build system (Poetry)
├── poetry.lock                 # exact versions, written by `poetry install`
├── README.md                   # short overview, shown on PyPI and at the top of the documentation
├── LICENSE
├── docs/                       # the documentation (Sphinx)
│   ├── Makefile
│   ├── make.bat
│   ├── requirements.txt        # packages Read the Docs installs to build it
│   └── source/
│       ├── conf.py             # Sphinx settings
│       ├── index.rst           # includes the README, then the contents
│       ├── usage.rst           # installation, a quick example, and the guides
│       ├── modules.rst         # the API reference, made by sphinx-apidoc
│       ├── FAIRmaterials.rst
│       ├── *.md                # one page per topic
│       └── _static/            # logo, figure and custom.css
├── src/FAIRmaterials/
│   ├── __init__.py             # public functions and __version__
│   ├── jsonld_manipulation.py  # add_instance, get_value, list_nodes, find_nodes, links, diff_jsonld, validate_jsonld
│   ├── ontology.py             # get_ontology, class_properties
│   ├── plot.py                 # plot_jsonld
│   ├── csv_to_ttl.py           # csv_to_ttl: CSV of ontology classes -> Turtle
│   ├── cco_labels.json         # Common Core Ontologies names -> codes, used by csv_to_ttl
│   ├── visualizer.html         # the graph viewer page that plot writes for .html
│   └── cli.py                  # the `fairmaterials` command (main())
└── tests/
    ├── test_fairmaterials.py
    ├── test_csv_to_ttl.py
    └── test_docs.py
```

`ontology.py` is the only module that needs `rdflib` or FAIRLinked, and it imports them only when a function is called, so everything else works without them.

## The pyproject.toml file

`pyproject.toml` is the project's metadata. You can edit by hand the version, description, authors, readme, license and `packages`. Do not edit the dependencies by hand: use `poetry add`, which also updates `poetry.lock`. The `[build-system]` table tells pip which tool builds the package, here `poetry-core`. Run `poetry check` to validate the file.

## Run the tests

```bash
poetry install
poetry run pytest
```

The tests cover adding values and nodes, querying, comparing, every validation check, the plot options, the command-line commands including exit codes, and the structure of these documentation sources. They use small in-memory documents, so no data files are needed.

## Build the documentation

The documentation is built with [Sphinx](https://www.sphinx-doc.org/) from the files in `docs/source`. Markdown pages and the README are read with `myst-parser`, the theme is `furo`, and the function pages come from the docstrings through `sphinx.ext.autodoc`. All of these are in the `dev` group, so install them in the project's environment and run Sphinx with `poetry run`:

```bash
cd docs
poetry run make html
```

The pages are written to `docs/build/html`. To look at them, start a small web server and open `localhost:8000` in a browser:

```bash
cd build/html
python -m http.server 8000
```

If you add a module to `src/FAIRmaterials`, regenerate the API pages from the Python package folder, then build again:

```bash
poetry run sphinx-apidoc -o docs/source src/FAIRmaterials -f
cd docs
poetry run make clean
poetry run make html
```

Read the Docs builds its own copy of the documentation. The repository root contains `.readthedocs.yaml`, which specifies the Sphinx configuration and dependencies under `Python/FAIRmaterials/docs/`.

## Publish a release to PyPI

1. Raise the version in **both** `pyproject.toml` and `src/FAIRmaterials/__init__.py`. PyPI never accepts a version number twice, and pip only installs the new release if its number is higher than the latest one.
2. Build the files and check them:

    ```bash
    poetry build
    poetry run twine check dist/*
    ```

    `poetry build` writes the `.whl` and `.tar.gz` files to `dist/`. `twine check` should say `PASSED` for both.

3. Try the upload on TestPyPI first. Create a token on test.pypi.org, then:

    ```bash
    poetry config repositories.testpypi https://test.pypi.org/legacy/
    poetry config pypi-token.testpypi pypi-YOUR_TEST_TOKEN_HERE
    poetry publish -r testpypi
    ```

4. Tag the commit containing the version change and push that tag to `cwru-sdle/FAIRmaterials`. For version 0.5.1, use `git tag v0.5.1` and `git push origin v0.5.1`. The **Publish to PyPI** workflow builds the tagged source and uploads the wheel and source distribution to PyPI.

## Update the graph viewer

`src/FAIRmaterials/visualizer.html` is a copy of the MDS-Onto JSON-LD graph viewer. To use a newer version, replace that file.

`plot` writes the `.html` page by adding three small elements at the end of the viewer page: your data, the options, and a script that hands the data to the viewer. That script uses these names from the viewer's own script, so a new version has to keep them: `render`, `rawGraph`, `els` (with `toggleShared`, `toggleRelationLabels`, `toggleLiterals`, `toggleFullId`, `hideBlankBtn`, `colorSwatches`, `legendPropertyDot` and `filename`), `nodeTheme`, `hideBlankValuesOn`, `NODE_THEMES`, `currentNodes` and `currentEdges`. One test checks that they are all still there, so a change that removes one fails the tests instead of breaking the page.

The bundled copy is the viewer plus a small patch, marked with `FAIRmaterials patch` comments in three places. It keeps the nodes and the camera exactly where they are when you change a control. Without it, the layout slides a few pixels and the zoom changes each time the graph is redrawn. If you update the viewer, either keep these three pieces or fix the same thing in the viewer itself. A test checks that they are present.

