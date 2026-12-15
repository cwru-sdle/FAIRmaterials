"""Add, query, compare, validate and plot MDS-Onto JSON-LD files, and convert CSV class sheets to Turtle."""
from .jsonld_manipulation import (add_instance, diff_jsonld, find_nodes, get_value, links, list_nodes,
                   validate_jsonld)
from .csv_to_ttl import csv_to_ttl
from .ontology import class_properties, get_ontology
from .plot import plot_jsonld

__version__ = "0.5.1"

__all__ = [
    "add_instance", "get_value", "list_nodes", "find_nodes", "links",
    "diff_jsonld", "validate_jsonld", "get_ontology", "class_properties", "plot_jsonld", "csv_to_ttl",
]
