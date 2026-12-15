"""Editing, querying, comparing and validating JSON-LD files (standard library only,
except for the optional ontology checks)."""
import copy
import json
from datetime import datetime, timezone

from .ontology import class_properties, get_ontology

SKOS = "http://www.w3.org/2004/02/skos/core#"


# ---------------------------------------------------------------- helpers ---
def _local(x):
    """Short name of an @id, like the viewer's localName()."""
    if isinstance(x, dict):
        x = x.get("@id", "")
    x = str(x)
    if x.startswith("_:"):
        return x[2:]
    if ":" in x:
        return x.split(":")[-1]
    if "/" in x:
        return x.split("/")[-1]
    return x


def _aslist(v):
    return [] if v is None else (v if isinstance(v, list) else [v])


def _first(v):
    v = _aslist(v)
    return v[0] if v else None


def _as_text(v):
    if isinstance(v, dict):
        return str(v.get("@id", v.get("@value", v)))
    return str(v)


# --------------------------------------------------------------------- add ---
def _find_template(graph, class_type):
    """Find the first node of a class. Returns (the class's exact @type, that node).
    The class name ignores capitalization and the prefix: "smiles", "SMILES" and "mds:SMILES" all find mds:SMILES."""
    want = class_type.strip().lower()
    types = []
    for n in graph:
        for t in _aslist(n.get("@type")):
            if isinstance(t, str) and t not in types:
                types.append(t)
    if class_type in types:
        chosen = class_type
    else:
        hits = [t for t in types if want in (t.lower(), t.split(":")[-1].lower())]
        if len(hits) > 1:
            raise ValueError(f"'{class_type}' matches several classes: {', '.join(hits)}. "
                             f"Write the prefix, for example {hits[0]}.")
        if not hits:
            raise ValueError(f"No node of class '{class_type}' in this file, so there is nothing to copy. "
                             f"Classes in the file: {', '.join(sorted(types)) or '(none)'}.")
        chosen = hits[0]
    return chosen, next(n for n in graph if chosen in _aslist(n.get("@type")))


def _append_value(doc, graph, name, value, unit, ontology):
    """Add `value` to the qudt:value of one existing node (the default way of adding)."""
    if ontology is not None and ontology is not False:
        raise ValueError("The ontology option only applies to a new node. Add new_node=True (--new-node) to create one.")
    by_id = {n.get("@id"): n for n in graph}
    if name in by_id:                                   # an exact @id picks the node directly
        node = by_id[name]
    else:
        cls, _ = _find_template(graph, name)
        nodes = [n for n in graph if cls in _aslist(n.get("@type"))]
        if len(nodes) > 1:
            raise ValueError(f"There are {len(nodes)} {cls} nodes ({', '.join(n['@id'] for n in nodes)}). "
                             "Say which one by giving its @id instead of the class name, "
                             "or create a separate node (new_node=True / --new-node).")
        node = nodes[0]

    if unit:
        wanted = unit if ":" in unit else f"unit:{unit}"
        current = node.get("qudt:hasUnit")
        current = current.get("@id") if isinstance(current, dict) else None
        if current and current != wanted:
            raise ValueError(f"{node['@id']} uses the unit {current}, and all values of one node share a unit. "
                             "Use the same unit, or create a separate node (new_node=True / --new-node).")
        if not current:
            node["qudt:hasUnit"] = {"@id": wanted}

    existing = node.get("qudt:value")
    items = [] if existing in (None, "", []) else (list(existing) if isinstance(existing, list) else [existing])
    if any(_value_text(i) == _value_text(value) for i in items):
        return doc                                      # already there: nothing changes
    items.append(value)
    node["qudt:value"] = items[0] if len(items) == 1 else items
    node["prov:generatedAtTime"] = {"@type": "xsd:dateTime", "@value": datetime.now(timezone.utc).isoformat()}
    return doc


def add_instance(jsonld, class_type, value, unit=None, ontology=None, node_id=None, new_node=False):
    """Add a value to the JSON-LD, by default to an existing node.

    By default the value is added to the node's ``qudt:value`` list. A single value becomes a list, and a value
    that is already there is not added twice. The node's ``prov:generatedAtTime`` is set to the time of the change.

    With ``new_node=True`` (or when ``node_id`` is given) a separate node is created instead: a copy of the first
    node of the class with the new value, linked from every node that points to the original.

    Args:
        jsonld: The JSON-LD, as a file path or a dict. It is not changed.
        class_type: The class of the node, for example ``"SMILES"``, ``"smiles"`` or ``"mds:SMILES"``. The name
            ignores capitalization and the prefix, but the whole name has to match. When the file has several
            nodes of the class, give the exact ``@id`` of the node instead.
        value: The value to add.
        unit: Optional unit, for example ``"DEG_C"`` or ``"unit:DEG_C"``. All values of one node share a unit, so
            it has to be the node's own unit.
        ontology: Only for a separate node. ``None`` copies ``skos:altLabel`` and ``skos:definition`` from the
            existing node. ``True``, a file path or an rdflib graph takes them from MDS-Onto instead.
        node_id: The ``@id`` of a separate node, used exactly as given. ``None`` generates ``<class>.<row>``, with
            ``-2``, ``-3`` and so on if that id is taken. Giving it also means ``new_node=True``.
        new_node: Create a separate node instead of adding to the existing one.

    Returns:
        A new dict with the change. Nothing is written to disk.

    Raises:
        ValueError: If the file has no node of that class (the message lists the classes in the file), if the class
            has several nodes, if the unit differs from the node's unit, or if ``node_id`` already exists."""
    doc = json.load(open(jsonld)) if isinstance(jsonld, str) else copy.deepcopy(jsonld)
    graph = doc["@graph"]
    if not (new_node or node_id):
        return _append_value(doc, graph, class_type, value, unit, ontology)

    # An existing instance of the class is the template (row, creator, links...)
    cls, tpl = _find_template(graph, class_type)

    # The id: the one you gave, or generated as mds:SMILES.<row>, then -2, -3, ...
    ids = {n["@id"] for n in graph}
    if node_id:
        if node_id in ids:
            raise ValueError(f"A node with @id '{node_id}' already exists")
        new_id = node_id
    else:
        if not tpl.get("mds:row"):
            raise ValueError(f"The existing {cls} node ({tpl['@id']}) has no mds:row to build the new id from. "
                             "Give the new node an id yourself (node_id= / --id=).")
        base, new_id, i = f"{cls}.{tpl['mds:row']}", f"{cls}.{tpl['mds:row']}", 1
        while new_id in ids:
            i += 1
            new_id = f"{base}-{i}"

    # New node = copy of template, with only the new things changed
    new = copy.deepcopy(tpl)
    new["@id"] = new_id
    new["qudt:value"] = value
    new["prov:generatedAtTime"] = {"@type": "xsd:dateTime",
                                   "@value": datetime.now(timezone.utc).isoformat()}
    if unit:
        new["qudt:hasUnit"] = {"@id": unit if ":" in unit else f"unit:{unit}"}

    # Class-level properties from the ontology
    if ontology is not None and ontology is not False:
        props = class_properties(cls, ontology)
        if props.get(SKOS + "altLabel"):
            new["skos:altLabel"] = props[SKOS + "altLabel"][0]
        if props.get(SKOS + "definition"):
            new["skos:definition"] = props[SKOS + "definition"][0]

    # Whoever points to the template (e.g. the Compound) also points to the new node
    old_ref, new_ref = {"@id": tpl["@id"]}, {"@id": new_id}
    for node in graph:
        for pred, val in node.items():
            if val == old_ref:
                node[pred] = [old_ref, new_ref]
            elif isinstance(val, list) and old_ref in val:
                val.append(new_ref)

    graph.append(new)
    return doc


# --------------------------------------------------------------------- get ---
def get_value(jsonld, name, all=False):
    """Return the ``qudt:value`` of the node whose class (``@type``) is ``name``.

    The whole class name has to match, ignoring capitalization and the prefix: ``"smiles"`` finds ``SMILES`` but
    not ``CanonicalSMILES``.

    Args:
        jsonld: The JSON-LD, as a file path or a dict.
        name: The class, for example ``"SMILES"``, ``"mds:SMILES"`` or ``"smiles"``.
        all: If ``True``, return the values of all matching nodes as a list. Otherwise return the first one.

    Returns:
        The value of the first matching node, or a list with one entry per matching node.

    Raises:
        ValueError: If no node has that class. The message lists the classes in the file."""
    graph = _graph_of(jsonld)
    matches = list_nodes(graph, name)
    if not matches:
        known = sorted({t for n in graph for t in _aslist(n.get("@type")) if isinstance(t, str)})
        raise ValueError(f"No node with @type '{name}'. Known types: {known}")
    values = [n.get("qudt:value") for n in matches]
    return values if all else values[0]


# ------------------------------------------------------------------- query ---
def _graph_of(jsonld):
    doc = json.load(open(jsonld)) if isinstance(jsonld, str) else jsonld
    return doc["@graph"] if isinstance(doc, dict) else doc


def _value_text(v):
    return str(v["@value"] if isinstance(v, dict) and "@value" in v else v)


def list_nodes(jsonld, name=None):
    """List the nodes of a file, or only those of one class.

    Args:
        jsonld: The JSON-LD, as a file path or a dict.
        name: Optional class, for example ``"SMILES"``, ``"mds:SMILES"`` or ``"smiles"``. Capitalization and the
            prefix are ignored. ``None`` lists every node.

    Returns:
        A list of node dicts."""
    graph = _graph_of(jsonld)
    if name is None:
        return graph
    want = name.lower()
    return [n for n in graph
            if any(want in (t.lower(), t.split(":")[-1].lower())
                   for t in _aslist(n.get("@type")) if isinstance(t, str))]


def find_nodes(jsonld, text, exact=False, key="qudt:value"):
    """Find nodes by one of their values.

    Args:
        jsonld: The JSON-LD, as a file path or a dict.
        text: The text to look for, ignoring capitalization.
        exact: If ``True``, the whole value has to equal ``text``. Otherwise it only has to contain it.
        key: The property to search, ``"qudt:value"`` by default.

    Returns:
        A list of node dicts."""
    want = str(text).lower()
    hits = []
    for n in _graph_of(jsonld):
        for v in _aslist(n.get(key)):
            s = _value_text(v).lower()
            if (s == want) if exact else (want in s):
                hits.append(n)
                break
    return hits


def links(jsonld, name):
    """Show what nodes point to and what points to them.

    Args:
        jsonld: The JSON-LD, as a file path or a dict.
        name: A class (``"Compound"``, ``"mds:Compound"`` or ``"compound"``) or the exact ``@id`` of a node. Every
            matching node is included.

    Returns:
        A dict with one entry per matching node, ``{node_id: {"out": [(predicate, target_id), ...], "in":
        [(source_id, predicate), ...]}}``.

    Raises:
        ValueError: If nothing matches."""
    graph = _graph_of(jsonld)
    if name in {n.get("@id") for n in graph}:
        wanted = [name]
    else:
        wanted = [n["@id"] for n in list_nodes(graph, name) if n.get("@id")]
    if not wanted:
        raise ValueError(f"No node with @id or @type '{name}'. Use list_nodes() to see the ids and types.")
    result = {nid: {"out": [], "in": []} for nid in wanted}
    for n in graph:
        for key, val in n.items():
            if key.startswith("@"):
                continue
            for t in _aslist(val):
                if isinstance(t, dict) and "@id" in t:
                    if n.get("@id") in result:
                        result[n["@id"]]["out"].append((key, t["@id"]))
                    if t["@id"] in result:
                        result[t["@id"]]["in"].append((n["@id"], key))
    return result


# -------------------------------------------------------------------- diff ---
def _by_id(jsonld):
    return {n["@id"]: n for n in _graph_of(jsonld) if n.get("@id")}


def _normalised(node):
    """Order-insensitive form of a node, so a reordered list doesn't count as a change."""
    return {k: sorted(json.dumps(i, sort_keys=True) for i in _aslist(v)) for k, v in node.items()}


def _link_set(nodes):
    return {(nid, k, t["@id"]) for nid, n in nodes.items() for k, v in n.items()
            if not k.startswith("@") for t in _aslist(v) if isinstance(t, dict) and "@id" in t}


def diff_jsonld(old, new):
    """Compare two versions of a JSON-LD file.

    Nodes are matched by ``@id``. A node is changed when any of its properties differs. Reordering a list does not
    count as a change.

    Args:
        old: The earlier version, as a file path or a dict.
        new: The later version, as a file path or a dict.

    Returns:
        A dict with the lists ``added``, ``removed`` and ``changed`` (node ids), and ``added_links`` and
        ``removed_links`` (tuples of source, predicate and target)."""
    a, b = _by_id(old), _by_id(new)
    return {
        "added": [i for i in b if i not in a],
        "removed": [i for i in a if i not in b],
        "changed": [i for i in b if i in a and _normalised(a[i]) != _normalised(b[i])],
        "added_links": sorted(_link_set(b) - _link_set(a)),
        "removed_links": sorted(_link_set(a) - _link_set(b)),
    }


# ---------------------------------------------------------------- validate ---
def _prefix_of(term):
    """'mds:Foo' -> 'mds'; full IRIs, @keywords and blank nodes have no prefix."""
    if not isinstance(term, str) or term.startswith(("@", "_:")) or "://" in term or ":" not in term:
        return None
    return term.split(":", 1)[0]


def validate_jsonld(jsonld, ontology=None, units=None):
    """Check a JSON-LD file for problems.

    The checks that always run:

    * ``missing-type``: a node without ``@type``.
    * ``duplicate-id``: the same ``@id`` declared more than once.
    * ``dangling-link``: a link to an ``mds:`` style node that is not in the file.
    * ``unknown-prefix``: a prefix that is not declared in ``@context``.
    * ``blank-value``: ``qudt:value`` is empty or ``BLANK``.
    * ``isolated``: a node with no links to or from any other node.
    * ``mixed-units``: instances of one class that use different units.

    With ``ontology``, ``unknown-class`` also reports an ``@type`` that is not a class in MDS-Onto. With ``units``,
    ``unknown-unit`` reports a unit that is not in your list.

    Args:
        jsonld: The JSON-LD, as a file path or a dict.
        ontology: Optional MDS-Onto: a file path, an rdflib graph, or ``True`` to download it.
        units: Optional list of allowed units, for example ``["UNITLESS", "DEG_C"]``.

    Returns:
        A list of issues, errors first. Each issue is a dict with the keys ``level`` (``"error"`` or
        ``"warning"``), ``check``, ``node`` and ``message``. An empty list means every check passed."""
    doc = json.load(open(jsonld)) if isinstance(jsonld, str) else jsonld
    graph = doc["@graph"] if isinstance(doc, dict) else doc
    issues = []

    def add(level, check, node, message):
        issues.append({"level": level, "check": check, "node": node, "message": message})

    ids = [n.get("@id") for n in graph if n.get("@id")]
    id_set = set(ids)

    # no @type / duplicate ids
    for n in graph:
        if not n.get("@type"):
            add("error", "missing-type", n.get("@id"), "node has no @type")
    for i in sorted({i for i in ids if ids.count(i) > 1}):
        add("error", "duplicate-id", i, f"declared {ids.count(i)} times")

    # links: dangling targets, and which nodes are connected at all
    node_prefixes = {_prefix_of(i) for i in id_set} - {None}
    connected = set()
    for n in graph:
        src = n.get("@id")
        for key, val in n.items():
            if key.startswith("@"):
                continue
            for t in _aslist(val):
                if not (isinstance(t, dict) and t.get("@id")):
                    continue
                tgt = t["@id"]
                if tgt in id_set:
                    connected.update((src, tgt))
                elif _prefix_of(tgt) in node_prefixes:  # looks like one of our nodes, but it isn't there
                    add("error", "dangling-link", src, f"{key} points to '{tgt}', which is not in the file")
    for i in sorted(id_set - connected):
        add("warning", "isolated", i, "no links to or from any other node")

    # prefixes used but not declared in @context
    ctx = doc.get("@context") if isinstance(doc, dict) else None
    declared = set()
    for c in _aslist(ctx):
        if isinstance(c, dict):
            declared |= set(c)
    if declared:
        used = {}
        for n in graph:
            terms = [n.get("@id")] + _aslist(n.get("@type")) + [k for k in n if not k.startswith("@")]
            for v in n.values():
                terms += [t["@id"] for t in _aslist(v) if isinstance(t, dict) and isinstance(t.get("@id"), str)]
            for term in terms:
                p = _prefix_of(term)
                if p and p not in declared:
                    used.setdefault(p, set()).add(n.get("@id"))
        for p, nodes in sorted(used.items()):
            add("error", "unknown-prefix", sorted(nodes)[0],
                f"prefix '{p}:' is used in {len(nodes)} node(s) but not declared in @context")

    # blank values
    for n in graph:
        for v in _aslist(n.get("qudt:value")):
            t = _value_text(v).strip().lower()
            if t in ("", "blank"):
                add("warning", "blank-value", n.get("@id"), "qudt:value is empty or BLANK")
                break

    # units: same class should use the same unit
    by_class = {}
    for n in graph:
        u = n.get("qudt:hasUnit")
        if isinstance(u, dict) and u.get("@id"):
            for t in _aslist(n.get("@type")):
                by_class.setdefault(t, {}).setdefault(u["@id"], []).append(n.get("@id"))
    for cls, used_units in sorted(by_class.items()):
        if len(used_units) > 1:
            parts = [f"{_local(u)}: {', '.join(nodes[:3])}" for u, nodes in used_units.items()]
            add("warning", "mixed-units", cls, "instances use different units - " + "; ".join(parts))
    if units is not None:
        allowed = {_local(u) for u in units}
        for n in graph:
            u = n.get("qudt:hasUnit")
            if isinstance(u, dict) and u.get("@id") and _local(u["@id"]) not in allowed:
                add("error", "unknown-unit", n.get("@id"), f"unit '{_local(u['@id'])}' is not in the allowed list")

    # classes that MDS-Onto does not know
    if ontology is not None and ontology is not False:
        g = get_ontology(ontology)
        known = {str(x).split("#")[-1].split("/")[-1] for x in set(g.subjects())}
        unknown = {}
        for n in graph:
            for t in _aslist(n.get("@type")):
                if isinstance(t, str) and _local(t) not in known:
                    unknown.setdefault(t, []).append(n.get("@id"))
        for t, nodes in sorted(unknown.items()):
            add("warning", "unknown-class", t, f"not a class in the ontology ({len(nodes)} node(s), e.g. {nodes[0]})")

    return sorted(issues, key=lambda i: (i["level"] != "error", i["check"], str(i["node"])))
