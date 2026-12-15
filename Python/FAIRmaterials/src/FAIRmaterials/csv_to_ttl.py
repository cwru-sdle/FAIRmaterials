"""Convert a CSV of ontology classes into a Turtle (.ttl) file that follows MDS-Onto.

This is a Python port of the FAIRmaterials "CSV to TTL" web converter. It follows the same rules, so
the same CSV gives the same Turtle. Standard library only.
"""
import csv
import io
import json
import os
import re
from functools import lru_cache
from importlib.resources import files

DEFAULT_PREFIXES = [
    "@prefix cco: <https://www.commoncoreontologies.org/> .",
    "@prefix dc: <http://purl.org/dc/elements/1.1/> .",
    "@prefix dcat: <http://www.w3.org/ns/dcat#> .",
    "@prefix dcterms: <http://purl.org/dc/terms/> .",
    "@prefix obo: <http://purl.obolibrary.org/obo/> .",
    "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
    "@prefix qudt: <http://qudt.org/schema/qudt/> .",
    "@prefix rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#> .",
    "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
    "@prefix skos: <http://www.w3.org/2004/02/skos/core#> .",
    "@prefix xsd: <http://www.w3.org/2001/XMLSchema#> .",
    "@prefix mdsdom: <https://cwrusdle.bitbucket.io/mdsdom/> .",
    "@prefix goo: <https://ucf-henat.github.io/GeoOutageOnto/#> .",
    "@prefix mds: <https://cwrusdle.bitbucket.io/files/MDS_Onto/index-en.html#> .",
    "@prefix prov: <http://www.w3.org/ns/prov#> .",
]

REQUIRED = ["class", "superclass", "definition", "altlabel"]
OPTIONAL = ["indomain", "studystage"]

# "Whitespace" the way JavaScript defines it (what trim() and \s use), so results match the web converter.
_WS = "\t\n\v\f\r \u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000\ufeff"
_TRIM = re.compile(f"^[{_WS}]+|[{_WS}]+$")
_SPACES = re.compile(f"[{_WS}]+")
_OBO = re.compile(r"(bfo|envo|ro|rxno):([^\n\r\u2028\u2029]+)", re.I)
_CCO_CODE = re.compile(r"ont[0-9]+", re.I)
_QUOTED = re.compile(r'"[^\n\r\u2028\u2029]*"')


# ------------------------------------------------------------------ text helpers ---
def _trim(v):
    return "" if v is None else _TRIM.sub("", str(v))


def _escape_quotes(x):
    return _trim(x).replace('"', '\\"')


def _normalize_obo(raw):
    """'ENVO:21001215' -> 'obo:ENVO_21001215'. BFO, ENVO, RO and RXNO terms live under the obo: prefix."""
    v = _trim(raw)
    m = _OBO.fullmatch(v)
    if not m:
        return v
    prefix = m.group(1).upper()
    local = _trim(m.group(2))
    if not re.match(f"{prefix}_", local, re.I):
        local = f"{prefix}_{local}"
    return "obo:" + local


def _pascal(s):
    """'Sample Size' -> 'SampleSize'."""
    return "".join(w[0].upper() + w[1:] for w in _SPACES.split(s) if w)


def _pascalize(raw):
    v = _trim(raw)
    if v == "":
        return v
    if ":" in v:  # already prefixed: treated as an existing IRI, not free text
        return _normalize_obo(v)
    return _pascal(v)


def _alt_labels(raw):
    """'peak, area' -> '"Peak", "Area"' (a Turtle object list, each value quoted on its own)."""
    v = _trim(raw)
    if v == "":
        return ""
    parts = [_escape_quotes(_pascalize(p)) for p in (_trim(s) for s in v.split(",")) if p != ""]
    return ", ".join(f'"{p}"' for p in parts)


def _local_name(v):
    return v[v.rfind(":") + 1:] if ":" in v else v


def _label_key(s):
    return _SPACES.sub(" ", _trim(s).lower())


@lru_cache(maxsize=1)
def _cco_labels():
    """Lower-case CCO label (or alternative label) -> CCO code, e.g. 'person' -> 'ont00001262'."""
    return json.loads(files(__package__).joinpath("cco_labels.json").read_text(encoding="utf-8"))


def _resolve_superclass(raw, class_prefix):
    """Turn a superclass value into a real term reference.
    A bare name or 'cco:<name>' is looked up among the Common Core Ontologies; real codes and other
    prefixed values pass through; an unknown name falls back to PascalCase so the Turtle stays valid."""
    v = _trim(raw)
    if v == "":
        return ""
    labels = _cco_labels()
    if ":" not in v:
        key = _label_key(v)
        if key in labels:
            return "cco:" + labels[key]
        return class_prefix + _pascal(v)
    i = v.index(":")
    prefix_part, after = _trim(v[:i]), _trim(v[i + 1:])
    if prefix_part.lower() == "cco" and not _CCO_CODE.fullmatch(_trim(after)):
        key = _label_key(after)
        if key in labels:
            return "cco:" + labels[key]
        return "cco:" + _pascal(after)
    return _normalize_obo(v)


def _format_indomain(raw, domain_prefix):
    """One value gets the domain prefix; several become a Turtle object list, one per line."""
    v = _trim(raw)
    if v == "":
        return ""
    parts = [p for p in (_trim(s) for s in v.split(",")) if p != ""]
    if not parts:
        return ""
    resolved = [_normalize_obo(p) if ":" in p else domain_prefix + p for p in parts]
    if len(resolved) == 1:
        return resolved[0]
    return resolved[0] + "  ,\n" + "  ,\n".join("          " + r for r in resolved[1:])


# ------------------------------------------------------------------ reading the CSV ---
def _guess_delimiter(text):
    """Pick the delimiter that gives the most consistent number of fields (same idea as Papa Parse)."""
    best, best_delta, best_avg = ",", None, None
    for delim in [",", "\t", "|", ";", "\x1e", "\x1f"]:
        rows = []
        try:
            for row in csv.reader(io.StringIO(text, newline=""), delimiter=delim):
                rows.append(row)
                if len(rows) == 10:
                    break
        except csv.Error:
            pass
        delta, prev, total, empty = 0, None, 0, 0
        for row in rows:
            if row == []:  # empty line
                empty += 1
                continue
            n = len(row)
            total += n
            if prev is None:
                prev = n
            elif n > 0:
                delta += abs(n - prev)
                prev = n
        avg = total / (len(rows) - empty) if len(rows) - empty > 0 else 0
        if (best_delta is None or delta <= best_delta) and (best_avg is None or avg > best_avg) and avg > 1.99:
            best, best_delta, best_avg = delim, delta, avg
    return best


def _read_csv_text(text):
    """CSV text -> (columns, rows). Header cells are trimmed; empty lines are skipped."""
    text = _trim(text)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=_guess_delimiter(text), strict=True)
    try:
        table = [r for r in reader if r != []]
    except csv.Error as e:
        raise ValueError(f"CSV parse error: {e}") from e
    if not table:
        return [], []
    columns, seen = [], {}
    for h in table[0]:
        h = _trim(h)
        if h in seen:  # repeated header names get a number, like the web converter's parser does
            seen[h] += 1
            h = f"{h}_{seen[h]}"
        else:
            seen[h] = 0
        columns.append(h)
    rows = []
    for r in table[1:]:
        if len(r) < len(columns):
            raise ValueError(f"CSV parse error: Too few fields: expected {len(columns)} fields but parsed {len(r)}")
        if len(r) > len(columns):
            raise ValueError(f"CSV parse error: Too many fields: expected {len(columns)} fields but parsed {len(r)}")
        rows.append(dict(zip(columns, r)))
    return columns, rows


def _cell(v):
    return "" if v is None or (isinstance(v, float) and v != v) else v  # None and NaN count as empty


def _table_from(source):
    """A file path, CSV text, a list of dicts, or a DataFrame -> (columns, rows)."""
    if hasattr(source, "to_dict"):  # pandas DataFrame
        source = source.to_dict("records")
    if isinstance(source, (list, tuple)):
        source = [{str(k): v for k, v in row.items()} for row in source]
        columns = []
        for row in source:
            for k in row:
                if k not in columns:
                    columns.append(k)
        return columns, [{c: _cell(row.get(c, "")) for c in columns} for row in source]
    if isinstance(source, str) and ("\n" in source or "\r" in source):
        return _read_csv_text(source)  # the CSV text itself
    with open(os.fspath(source), encoding="utf-8-sig", newline="") as f:
        return _read_csv_text(f.read())


# ------------------------------------------------------------------ generating the Turtle ---
def _map_columns(columns, names):
    """canonical name -> the actual column, matched ignoring case and punctuation ('Class_Name' = 'classname')."""
    by_key = {}
    for col in columns:
        by_key.setdefault(re.sub(r"[^a-z0-9]", "", str(col).lower()), col)
    return {name: by_key.get(name) for name in names}


def _blocks(columns, rows, class_prefix, domain_prefix, lang_tag):
    cm = _map_columns(columns, REQUIRED + OPTIONAL + ["label"])
    missing = [c for c in REQUIRED if not cm[c]]
    if missing:
        raise ValueError(f"The CSV is missing required column(s): {', '.join(missing)}. "
                         f"Required columns are: {', '.join(REQUIRED)}.")
    known = {c for c in cm.values() if c}
    extra_cols = [c for c in columns if c not in known]
    blocks = []

    for row in rows:
        cls = _pascalize(row.get(cm["class"]))
        if cls == "":
            continue
        superclass = _trim(row.get(cm["superclass"]))
        definition = _escape_quotes(row.get(cm["definition"]))
        raw_label = _trim(row.get(cm["label"])) if cm["label"] else ""
        label = _escape_quotes(_pascalize(raw_label)) if raw_label != "" else _escape_quotes(_local_name(cls))
        altlabel = _alt_labels(row.get(cm["altlabel"]))
        indomain = _trim(row.get(cm["indomain"])) if cm["indomain"] else ""
        studystage = _trim(row.get(cm["studystage"])) if cm["studystage"] else ""

        full_class = _normalize_obo(cls) if ":" in cls else class_prefix + cls
        full_indomain = _format_indomain(indomain, domain_prefix)

        lines = []
        if label != "":
            lines.append(f'    rdfs:label "{label}"{lang_tag}')
        if superclass != "":
            lines.append(f"    rdfs:subClassOf {_resolve_superclass(superclass, class_prefix)}")
        if altlabel != "":
            lines.append(f"    skos:altLabel {altlabel}")
        if definition != "":
            lines.append(f'    skos:definition "{definition}"{lang_tag}')
        if full_indomain != "":
            lines.append(f"    mds:inDomain {full_indomain}")
        if studystage != "":
            lines.append(f'    mds:hasStudyStage "{_escape_quotes(studystage)}"')

        for col in extra_cols:
            val = _trim(row.get(col))
            if val == "":
                continue
            pred = col if ":" in col else class_prefix + col
            if ":" in val:
                obj = _normalize_obo(val)
            elif _QUOTED.fullmatch(val):
                obj = val
            else:
                obj = f'"{_escape_quotes(val)}"'
            lines.append(f"    {pred} {obj}")

        if not lines:
            blocks.append(f"{full_class} a owl:Class .\n")
            continue
        for i in range(len(lines) - 1):
            lines[i] += " ;"
        lines[-1] += " ."
        blocks.append(f"{full_class} a owl:Class ;\n" + "\n".join(lines) + "\n")

    return "\n".join(blocks)


def csv_to_ttl(source, output=None, class_prefix="mds:", domain_prefix="mdsdom:", lang_tag="@en",
               include_prefixes=True):
    """Convert a CSV of ontology classes into Turtle that follows MDS-Onto.

    The columns are matched ignoring capitalization and punctuation. The required columns are ``class``,
    ``superclass``, ``definition`` and ``altlabel``. The optional columns are ``label``, ``indomain`` and
    ``studystage``. Any other column becomes an extra triple, with the column name as the predicate.

    Args:
        source: The CSV, as a file path, the CSV text itself, a list of dicts, or a pandas DataFrame.
        output: Optional file to write the Turtle to.
        class_prefix: Prefix for class names and for extra-column predicates.
        domain_prefix: Prefix for ``indomain`` values.
        lang_tag: Language tag added to labels and definitions.
        include_prefixes: Put the standard ``@prefix`` header at the top.

    Returns:
        The Turtle text.

    Raises:
        ValueError: For a missing required column or a malformed CSV."""
    class_prefix = _trim(class_prefix) or "mds:"
    domain_prefix = _trim(domain_prefix) or "mdsdom:"
    lang_tag = _trim(lang_tag) or "@en"

    columns, rows = _table_from(source)
    doc = _blocks(columns, rows, class_prefix, domain_prefix, lang_tag)
    if include_prefixes:
        doc = "\n".join(DEFAULT_PREFIXES) + "\n\n" + doc
    if output is not None:
        with open(os.fspath(output), "w", encoding="utf-8", newline="") as f:   # write the text exactly as it is
            f.write(doc)
    return doc
