# Overview

What the package does, and where to find each part.

## What it does

| Task | Command | Python functions |
|---|---|---|
| Add a value to a node (or a separate node) | `add` | [`add_instance`](python-functions.md#editing) |
| Read a value, list nodes, search by value, show links | `get`, `list`, `find`, `links` | [`get_value`, `list_nodes`, `find_nodes`, `links`](python-functions.md#querying) |
| See what changed between two files | `diff` | [`diff_jsonld`](python-functions.md#comparing) |
| Check a file for problems | `validate` | [`validate_jsonld`](python-functions.md#validating) |
| Look up a class in MDS-Onto | `show` | [`class_properties`](python-functions.md#ontology) |
| Draw the graph (interactive page or picture) | `plot` | [`plot_jsonld`](python-functions.md#plotting) |
| Convert a CSV of ontology classes to Turtle | `csv2ttl` | [`csv_to_ttl`](python-functions.md#converting) |

All functions leave your input file untouched. Anything that changes data returns a new object or writes a new file.

## Where to start

1. [Install it](installation.md), and see what it needs.
2. Follow the [quick start](quickstart.md) to add a value, check it and draw the result.
3. Read about the [expected data format](data-format.md) if your file is laid out differently.
4. Look up a command in the [command-line reference](command-line.md), or a function in the [Python functions](python-functions.md).
