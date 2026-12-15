"""Command-line interface: the `fairmaterials` command."""
import json
import os
import sys

from .jsonld_manipulation import (_aslist, _value_text, add_instance, diff_jsonld, find_nodes, get_value,
                   links, list_nodes, validate_jsonld)
from .csv_to_ttl import csv_to_ttl
from .ontology import class_properties
from .plot import plot_jsonld


COMMANDS = ("add", "get", "show", "list", "find", "links", "diff", "validate", "plot", "csv2ttl")

USAGE = (
    "Usage:\n"
    "  add:    fairmaterials add INPUT.jsonld CLASS_OR_ID VALUE [UNIT] [OUTPUT.jsonld] [--new-node] [--id=NEW_ID]\n"
    "                  [--ontology[=FILE.ttl]]\n"
    "  get:    fairmaterials get INPUT.jsonld CLASS\n"
    "  show:   fairmaterials show CLASS [--ontology=FILE.ttl]\n"
    "  list:   fairmaterials list INPUT.jsonld [TYPE]\n"
    "  find:   fairmaterials find INPUT.jsonld TEXT [--exact]\n"
    "  links:  fairmaterials links INPUT.jsonld CLASS_OR_ID\n"
    "  diff:   fairmaterials diff OLD.jsonld NEW.jsonld\n"
    "  validate: fairmaterials validate INPUT.jsonld [--ontology[=FILE.ttl]]\n"
    "  plot:   fairmaterials plot INPUT.jsonld [OUTPUT.html|.png|.svg|.pdf] [--values] [--unit] [--full-id]\n"
    "                [--no-edge-labels] [--hide-blank] [--theme=red|black|blue] [--compare=OLD.jsonld]\n"
    "  csv2ttl: fairmaterials csv2ttl INPUT.csv [OUTPUT.ttl] [--class-prefix=mds:] [--domain-prefix=mdsdom:]\n"
    "                 [--lang=@en] [--no-prefixes]\n"
    'Example: fairmaterials add ML-Ex-FAIRmat.jsonld SMILES "CCO"'
)


def _main():
    # --ontology = download MDS-Onto,  --ontology=file.ttl = read a local file
    args, onto, flags = [], None, []
    for a in sys.argv[1:]:
        if a == "--ontology":
            onto = True
        elif a.startswith("--ontology="):
            onto = a.split("=", 1)[1]
        elif a.startswith("--"):
            flags.append(a)
        else:
            args.append(a)

    def _line(n):
        v = n.get("qudt:value")
        return f"{n.get('@id')}  [{n.get('@type')}]  {'' if v is None else _value_text(_aslist(v)[0]) if len(_aslist(v)) == 1 else _aslist(v)}"

    if len(args) == 2 and args[0] == "validate":
        issues = validate_jsonld(args[1], ontology=onto)
        for i in issues:
            print(f"{i['level'].upper():8}{i['check']:16}{i['node']}\n{'':24}{i['message']}")
        n_err = sum(i["level"] == "error" for i in issues)
        print(f"\n{n_err} error(s), {len(issues) - n_err} warning(s)" if issues else "All checks passed")
        sys.exit(1 if n_err else 0)

    if args and args[0] == "list" and len(args) in (2, 3):
        for n in list_nodes(args[1], args[2] if len(args) == 3 else None):
            print(_line(n))
        sys.exit()

    if len(args) == 3 and args[0] == "find":
        hits = find_nodes(args[1], args[2], exact="--exact" in flags)
        print("\n".join(_line(n) for n in hits) or "No match")
        sys.exit()

    if len(args) == 3 and args[0] == "links":
        types = {}
        for n in list_nodes(args[1]):
            t = [x for x in _aslist(n.get("@type")) if isinstance(x, str)]
            types[n.get("@id")] = t[0] if t else "?"
        tag = lambda nid: f"{nid}  [{types[nid]}]" if nid in types else nid
        for nid, r in links(args[1], args[2]).items():
            print(tag(nid))
            print("  points to:")
            print("\n".join(f"    --{p}--> {tag(t)}" for p, t in r["out"]) or "    (nothing)")
            print("  pointed to by:")
            print("\n".join(f"    {tag(s_)} --{p}-->" for s_, p in r["in"]) or "    (nothing)")
            print()
        sys.exit()

    if len(args) == 3 and args[0] == "diff":
        d = diff_jsonld(args[1], args[2])
        for label, key in [("added", "added"), ("removed", "removed"), ("changed", "changed")]:
            print(f"{label}: {len(d[key])}")
            for i in d[key]:
                print("   ", i)
        print(f"new links: {len(d['added_links'])}")
        for s_, p, t in d["added_links"]:
            print(f"    {s_} --{p}--> {t}")
        print(f"removed links: {len(d['removed_links'])}")
        for s_, p, t in d["removed_links"]:
            print(f"    {s_} --{p}--> {t}")
        sys.exit()

    if args and args[0] == "plot" and len(args) in (2, 3):
        out_html = args[2] if len(args) == 3 else "graph.html"
        plot_jsonld(args[1], out_html, show_values="--values" in flags, show_unit="--unit" in flags,
                    edge_labels="--no-edge-labels" not in flags, full_id="--full-id" in flags,
                    hide_blank="--hide-blank" in flags,
                    theme=next((f.split("=", 1)[1] for f in flags if f.startswith("--theme=")), "red"),
                    compare_to=next((f.split("=", 1)[1] for f in flags if f.startswith("--compare=")), None))
        print(f"Wrote {out_html}" + (" - open it in a browser" if out_html.lower().endswith(".html") else ""))
        sys.exit()

    if args and args[0] == "csv2ttl" and len(args) in (2, 3):
        def flag(name, default):
            return next((f.split("=", 1)[1] for f in flags if f.startswith(name + "=")), default)

        out_ttl = args[2] if len(args) == 3 else os.path.splitext(args[1])[0] + ".ttl"
        try:
            ttl = csv_to_ttl(args[1], out_ttl, class_prefix=flag("--class-prefix", "mds:"),
                             domain_prefix=flag("--domain-prefix", "mdsdom:"), lang_tag=flag("--lang", "@en"),
                             include_prefixes="--no-prefixes" not in flags)
        except ValueError as e:
            sys.exit(f"Error: {e}")
        print(f"Wrote {out_ttl} ({ttl.count(' a owl:Class')} classes)")
        sys.exit()

    if len(args) == 2 and args[0] == "show":
        for pred, vals in class_properties(args[1], onto).items():
            print(pred, "->", vals)
        sys.exit()

    if len(args) == 3 and args[0] == "get":
        print(get_value(args[1], args[2], all=True))
        sys.exit()

    if args and args[0] == "add" and 4 <= len(args) <= 6:
        src, cls, val = args[1:4]
        unit = args[4] if len(args) > 4 else None
        dst = args[5] if len(args) > 5 else "out.jsonld"

        new_id = next((f.split("=", 1)[1] for f in flags if f.startswith("--id=")), None)

        out = add_instance(src, cls, val, unit, ontology=onto, node_id=new_id, new_node="--new-node" in flags)
        change = diff_jsonld(src, out)                       # compare before writing: the output may overwrite the input
        json.dump(out, open(dst, "w"), indent=2)
        if change["added"]:                                  # a separate node was created
            print(f"Added {change['added'][0]} (value {val!r}) -> {dst}")
        elif change["changed"]:                              # the value joined an existing node
            node = next(n for n in out["@graph"] if n["@id"] == change["changed"][0])
            print(f"Added {val!r} to {node['@id']}, which now has {len(_aslist(node.get('qudt:value')))} values -> {dst}")
        else:
            print(f"{val!r} is already there, so nothing was added -> {dst}")
        sys.exit()

    if args:
        what = "Unknown command" if args[0] not in COMMANDS else f"Wrong arguments for '{args[0]}'"
        sys.exit(f"{what}: fairmaterials {' '.join(args)}\n\n{USAGE}")
    sys.exit(USAGE)


def main():
    """Run the ``fairmaterials`` command.

    Problems are reported in one line, not as a traceback."""
    try:
        _main()
    except ImportError as e:
        sys.exit(f"Error: {e}\nThis feature needs an optional package (the extras are 'image' and 'ontology'). "
                 "See the installation page of the documentation.")
    except (ValueError, OSError) as e:       # a wrong class name, a missing file, a bad file: one line, no traceback
        sys.exit(f"Error: {e}")


if __name__ == "__main__":
    main()
