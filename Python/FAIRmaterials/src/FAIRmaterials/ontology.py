"""MDS-Onto lookup. The only module that needs the optional ontology dependencies
(FAIRLinked / rdflib); they are imported lazily, only when a function is called."""

def get_ontology(source=None):
    """Return MDS-Onto as an rdflib graph.

    Args:
        source: ``None`` or ``True`` downloads the latest version through FAIRLinked. A string is read as an
            ontology file, for example ``"MDS_Onto.ttl"``. An rdflib graph is returned as it is.

    Returns:
        An rdflib ``Graph``."""
    if source is None or source is True:
        from FAIRLinked.InterfaceMDS.load_mds_ontology import load_mds_ontology_graph
        return load_mds_ontology_graph()
    if isinstance(source, str):
        from rdflib import Graph
        return Graph().parse(source)
    return source


def class_properties(class_type, ontology=None):
    """Return everything MDS-Onto says about a class.

    The class is matched on its name only, so ``"InChI"`` and ``"mds:InChI"`` both work.

    Args:
        class_type: The class name, with or without a prefix.
        ontology: The ontology, as accepted by :func:`get_ontology`.

    Returns:
        A dict ``{predicate: [values]}``.

    Raises:
        ValueError: If the class is not in the ontology."""
    graph = get_ontology(ontology)
    name = class_type.split(":")[-1]
    props = {}
    for s in set(graph.subjects()):
        if str(s).split("#")[-1].split("/")[-1] == name:
            for p, o in graph.predicate_objects(s):
                props.setdefault(str(p), []).append(str(o))
    if not props:
        raise ValueError(f"Class '{name}' not found in the ontology")
    return props
