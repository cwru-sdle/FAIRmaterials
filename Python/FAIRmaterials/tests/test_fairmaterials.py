import copy
import json

import pytest

from FAIRmaterials import (add_instance, class_properties, diff_jsonld, find_nodes, get_value,
                          links, list_nodes, plot_jsonld, validate_jsonld)
from FAIRmaterials.cli import main

CTX = {
    "mds": "https://cwrusdle.bitbucket.io/files/MDS_Onto/index-en.html#",
    "cco": "https://www.commoncoreontologies.org/",
    "qudt": "http://qudt.org/schema/qudt/",
    "unit": "https://qudt.org/vocab/unit/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
}
ORCID = {"@id": "https://orcid.org/0000-0000-0000-0000"}


def make_doc():
    def node(cls, value):
        return {"@id": f"mds:{cls}.r1", "@type": f"mds:{cls}", "mds:row": "r1",
                "dcterms:creator": ORCID, "qudt:hasUnit": {"@id": "unit:UNITLESS"},
                "qudt:value": value, "skos:altLabel": cls, "skos:definition": ""}
    compound = {"@id": "mds:Compound.r1", "@type": "mds:Compound",
                "cco:ont00001879": [{"@id": "mds:SMILES.r1"}, {"@id": "mds:InChI.r1"}]}
    ctx = dict(CTX, dcterms="http://purl.org/dc/terms/")
    return {"@context": ctx, "@graph": [compound, node("SMILES", "CC(=O)O"), node("InChI", "InChI=1S/C2H4O2")]}


@pytest.fixture
def doc():
    return make_doc()


@pytest.fixture
def path(tmp_path, doc):
    p = tmp_path / "data.jsonld"
    p.write_text(json.dumps(doc))
    return str(p)


# ---------------------------------------------------------------- add ---
def test_add_instance(doc):
    before = copy.deepcopy(doc)
    out = add_instance(doc, "SMILES", "CCO", unit="DEG_C", new_node=True)
    assert doc == before                                   # input not modified
    new = out["@graph"][-1]
    assert new["@id"] == "mds:SMILES.r1-2"
    assert new["qudt:value"] == "CCO"
    assert new["qudt:hasUnit"] == {"@id": "unit:DEG_C"}
    assert new["mds:row"] == "r1"
    assert {"@id": "mds:SMILES.r1-2"} in out["@graph"][0]["cco:ont00001879"]   # parent link


def test_add_instance_ids_increment(doc):
    out = add_instance(add_instance(doc, "SMILES", "a", new_node=True), "SMILES", "b", new_node=True)
    assert [n["@id"] for n in out["@graph"] if n["@type"] == "mds:SMILES"] == [
        "mds:SMILES.r1", "mds:SMILES.r1-2", "mds:SMILES.r1-3"]


def test_add_instance_with_own_id(doc):
    out = add_instance(doc, "SMILES", "CCO", node_id="mds:SMILES.my_run")
    assert out["@graph"][-1]["@id"] == "mds:SMILES.my_run"
    assert {"@id": "mds:SMILES.my_run"} in out["@graph"][0]["cco:ont00001879"]   # parent links to it
    with pytest.raises(ValueError):
        add_instance(doc, "SMILES", "CCO", node_id="mds:SMILES.r1")             # id already taken
    assert len(doc["@graph"]) == 3                                               # nothing was added


def test_add_instance_takes_ontology_values(doc):
    class Fake:
        def subjects(self):
            return iter(["x#SMILES"])

        def predicate_objects(self, s):
            return iter([("http://www.w3.org/2004/02/skos/core#definition", "A line notation.")])
    out = add_instance(doc, "SMILES", "CCO", ontology=Fake(), new_node=True)
    assert out["@graph"][-1]["skos:definition"] == "A line notation."


def test_class_properties_not_found():
    class Fake:
        def subjects(self):
            return iter([])
    with pytest.raises(ValueError):
        class_properties("Nope", Fake())


# -------------------------------------------------------------- query ---
def test_get_value_and_list_and_find(doc):
    assert get_value(doc, "smiles") == "CC(=O)O"
    assert get_value(doc, "mds:InChI", all=True) == ["InChI=1S/C2H4O2"]
    with pytest.raises(ValueError):
        get_value(doc, "Nope")
    assert [n["@id"] for n in list_nodes(doc, "SMILES")] == ["mds:SMILES.r1"]
    assert len(list_nodes(doc)) == 3
    assert [n["@id"] for n in find_nodes(doc, "c(=o)")] == ["mds:SMILES.r1"]
    assert find_nodes(doc, "c(=o)", exact=True) == []


def test_links_by_class_and_by_id(doc):
    by_class = links(doc, "smiles")                       # class name, any capitalization, no prefix
    assert list(by_class) == ["mds:SMILES.r1"]
    r = by_class["mds:SMILES.r1"]
    assert r["in"] == [("mds:Compound.r1", "cco:ont00001879")]
    assert ("qudt:hasUnit", "unit:UNITLESS") in r["out"]
    assert links(doc, "mds:SMILES") == by_class           # with the prefix
    assert links(doc, "mds:SMILES.r1") == by_class        # exact @id still works


def test_links_several_nodes_of_one_class(doc):
    out = add_instance(doc, "SMILES", "CCO", new_node=True)
    both = links(out, "SMILES")
    assert list(both) == ["mds:SMILES.r1", "mds:SMILES.r1-2"]
    assert links(out, "mds:SMILES.r1-2") == {"mds:SMILES.r1-2": both["mds:SMILES.r1-2"]}
    assert len(links(out, "Compound")["mds:Compound.r1"]["out"]) == 3   # SMILES, InChI and the new SMILES


def test_links_unknown(doc):
    with pytest.raises(ValueError):
        links(doc, "nope")


# --------------------------------------------------------------- diff ---
def test_diff(doc):
    new = add_instance(doc, "SMILES", "CCO", new_node=True)
    d = diff_jsonld(doc, new)
    assert d["added"] == ["mds:SMILES.r1-2"]
    assert d["changed"] == ["mds:Compound.r1"]
    assert ("mds:Compound.r1", "cco:ont00001879", "mds:SMILES.r1-2") in d["added_links"]
    assert d["removed"] == [] and d["removed_links"] == []


def test_diff_ignores_list_order(doc):
    other = copy.deepcopy(doc)
    other["@graph"][0]["cco:ont00001879"].reverse()
    d = diff_jsonld(doc, other)
    assert d["changed"] == [] and d["added_links"] == []


# ----------------------------------------------------------- validate ---
def checks(issues):
    return {i["check"] for i in issues}


def test_validate_clean_doc(doc):
    assert validate_jsonld(doc) == []


def test_validate_finds_problems(doc):
    g = doc["@graph"]
    g[0]["cco:ont00001879"].append({"@id": "mds:Ghost.r1"})                 # dangling
    g.append(copy.deepcopy(g[1]))                                           # duplicate id
    g.append({"@id": "foo:Thing.1", "@type": "foo:Thing"})                  # unknown prefix, isolated
    g.append({"@id": "mds:NoType.1"})                                       # missing type
    g[2]["qudt:value"] = "BLANK"                                            # blank value
    g[1]["qudt:hasUnit"] = {"@id": "unit:PERCENT"}                          # mixed units (SMILES vs copy)
    found = checks(validate_jsonld(doc, units=["UNITLESS"]))
    assert {"dangling-link", "duplicate-id", "unknown-prefix", "missing-type",
            "blank-value", "isolated", "mixed-units", "unknown-unit"} <= found


def test_validate_unknown_class_with_ontology(doc):
    class Fake:
        def subjects(self):
            return iter(["x#Compound", "x#SMILES"])
    issues = validate_jsonld(doc, ontology=Fake())
    assert [i["node"] for i in issues if i["check"] == "unknown-class"] == ["mds:InChI"]


def test_validate_errors_sorted_first(doc):
    doc["@graph"].append({"@id": "mds:NoType.1"})
    levels = [i["level"] for i in validate_jsonld(doc)]
    assert levels == sorted(levels, key=lambda l: l != "error")


# --------------------------------------------------------------- plot ---
def embedded(html, element_id):
    """The JSON stored in one of the <script> elements that plot_jsonld adds to the viewer page."""
    start = html.index(f'id="{element_id}">') + len(f'id="{element_id}">')
    return json.loads(html[start:html.index("</script>", start)])


def test_plot_html_is_the_viewer_with_the_file_open(doc, tmp_path):
    out = tmp_path / "g.html"
    assert plot_jsonld(doc, str(out), show_values=True, theme="blue", title="My file") == str(out)
    html = out.read_text(encoding="utf-8")
    assert "<title>JSON-LD Graph Viewer</title>" in html          # the MDS-Onto viewer itself ...
    assert "vis-network" in html and "BSD 3-Clause" in html        # ... with its libraries and licence line
    assert embedded(html, "fairmaterials-data") == doc             # ... and the file already inside
    cfg = embedded(html, "fairmaterials-config")
    assert cfg["theme"] == "blue" and cfg["showValues"] is True and cfg["title"] == "My file"
    assert cfg["showUnit"] is False and cfg["edgeLabels"] is True and cfg["compare"] is None


def test_plot_html_title_defaults_to_file_name(path, tmp_path):
    out = tmp_path / "g.html"
    plot_jsonld(path, str(out))
    assert embedded(out.read_text(encoding="utf-8"), "fairmaterials-config")["title"] == "data.jsonld"


def test_plot_html_compare_config(doc, tmp_path):
    new = add_instance(doc, "SMILES", "CCO", new_node=True)
    out = tmp_path / "g.html"
    plot_jsonld(new, str(out), compare_to=doc)
    cmp = embedded(out.read_text(encoding="utf-8"), "fairmaterials-config")["compare"]
    assert cmp["added"] == ["mds:SMILES.r1-2"] and cmp["changed"] == ["mds:Compound.r1"]
    assert ["mds:Compound.r1", "cco:ont00001879", "mds:SMILES.r1-2"] in cmp["added_links"]


def test_plot_html_unknown_theme(doc, tmp_path):
    with pytest.raises(ValueError):
        plot_jsonld(doc, str(tmp_path / "g.html"), theme="green")


def test_plot_html_data_cannot_break_out_of_its_script_tag(doc, tmp_path):
    doc["@graph"][1]["qudt:value"] = "</script><b>x</script>"
    out = tmp_path / "g.html"
    plot_jsonld(doc, str(out), show_values=True)
    html = out.read_text(encoding="utf-8")
    assert "</script><b>" not in html
    assert embedded(html, "fairmaterials-data")["@graph"][1]["qudt:value"] == "</script><b>x</script>"


def test_plot_image_formats(doc, tmp_path):
    pytest.importorskip("matplotlib")
    pytest.importorskip("networkx")
    new = add_instance(doc, "SMILES", "CCO", new_node=True)
    png = tmp_path / "g.png"
    assert plot_jsonld(new, str(png), show_values=True, compare_to=doc) == str(png)
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    svg = tmp_path / "g.svg"
    plot_jsonld(new, str(svg))
    assert "<svg" in svg.read_text()


# ---------------------------------------------------------------- CLI ---
def run(monkeypatch, capsys, *argv):
    monkeypatch.setattr("sys.argv", ["fairmaterials", *argv])
    try:
        main()
        code = 0
    except SystemExit as e:
        code = e.code or 0
    return code, capsys.readouterr().out


def test_cli_add_get_list_find_links_diff(monkeypatch, capsys, path, tmp_path):
    out = str(tmp_path / "out.jsonld")
    code, text = run(monkeypatch, capsys, "add", path, "SMILES", "CCO", "UNITLESS", out, "--new-node")
    assert code == 0 and "Added mds:SMILES.r1-2 (value 'CCO')" in text
    assert "CC(=O)O" in run(monkeypatch, capsys, "get", out, "SMILES")[1]
    assert "mds:SMILES.r1-2" in run(monkeypatch, capsys, "list", out, "SMILES")[1]
    assert "mds:SMILES.r1-2" in run(monkeypatch, capsys, "find", out, "cco", "--exact")[1]
    text = run(monkeypatch, capsys, "links", out, "SMILES")[1]          # by class: both SMILES nodes
    assert "mds:SMILES.r1  [mds:SMILES]" in text and "mds:SMILES.r1-2  [mds:SMILES]" in text
    assert "mds:Compound.r1  [mds:Compound] --cco:ont00001879-->" in text
    assert "pointed to by" in run(monkeypatch, capsys, "links", out, "mds:SMILES.r1-2")[1]   # by id
    assert "added: 1" in run(monkeypatch, capsys, "diff", path, out)[1]


def test_cli_validate_exit_codes(monkeypatch, capsys, path, tmp_path, doc):
    code, text = run(monkeypatch, capsys, "validate", path)
    assert code == 0 and "All checks passed" in text
    doc["@graph"].append({"@id": "mds:NoType.1"})
    bad = tmp_path / "bad.jsonld"
    bad.write_text(json.dumps(doc))
    code, text = run(monkeypatch, capsys, "validate", str(bad))
    assert code == 1 and "missing-type" in text


def test_cli_plot_flags(monkeypatch, capsys, path, tmp_path):
    out = str(tmp_path / "v.html")
    code, text = run(monkeypatch, capsys, "plot", path, out, "--values", "--theme=black", "--unit")
    assert code == 0 and "Wrote" in text
    cfg = embedded(open(out, encoding="utf-8").read(), "fairmaterials-config")
    assert cfg["theme"] == "black" and cfg["showUnit"] is True and cfg["showValues"] is True


def test_plot_in_memory(doc):
    pytest.importorskip("matplotlib")
    pytest.importorskip("networkx")
    img = plot_jsonld(doc, output=None, show_values=True)
    assert img[:8] == b"\x89PNG\r\n\x1a\n"
    assert img._repr_png_() == bytes(img)          # what a notebook uses to display it


def test_cli_plot_png(monkeypatch, capsys, path, tmp_path):
    pytest.importorskip("matplotlib")
    pytest.importorskip("networkx")
    out = str(tmp_path / "v.png")
    code, text = run(monkeypatch, capsys, "plot", path, out, "--values")
    assert code == 0 and text.strip() == f"Wrote {out}"
    assert open(out, "rb").read(4) == b"\x89PNG"


def test_cli_add_with_id(monkeypatch, capsys, path, tmp_path):
    out = str(tmp_path / "o.jsonld")
    code, text = run(monkeypatch, capsys, "add", path, "SMILES", "CCO", "UNITLESS", out, "--id=mds:SMILES.my_run")
    assert code == 0 and "Added mds:SMILES.my_run" in text
    assert "mds:SMILES.my_run" in run(monkeypatch, capsys, "list", out, "SMILES")[1]


def test_cli_add_is_explicit(monkeypatch, capsys, path, tmp_path):
    out = str(tmp_path / "o.jsonld")
    # the old form without the word "add" is no longer an add: it is an unknown command
    monkeypatch.setattr("sys.argv", ["fairmaterials", path, "SMILES", "CCO", "UNITLESS", out])
    with pytest.raises(SystemExit) as e:
        main()
    assert "Unknown command" in str(e.value) and "add" in str(e.value)
    assert not (tmp_path / "o.jsonld").exists()
    # add with too few arguments names the command and shows the usage
    monkeypatch.setattr("sys.argv", ["fairmaterials", "add", path, "SMILES"])
    with pytest.raises(SystemExit) as e:
        main()
    assert "Wrong arguments for 'add'" in str(e.value)
    # a real add writes the default output file name when none is given
    monkeypatch.chdir(tmp_path)
    code, text = run(monkeypatch, capsys, "add", path, "SMILES", "CCO")
    assert code == 0 and (tmp_path / "out.jsonld").exists()


def test_cli_usage_when_no_args(monkeypatch, capsys):
    monkeypatch.setattr("sys.argv", ["fairmaterials"])
    with pytest.raises(SystemExit) as e:
        main()
    assert "Usage" in str(e.value)


def test_cli_missing_optional_package_is_one_line(monkeypatch, path, tmp_path):
    import sys
    monkeypatch.setitem(sys.modules, "matplotlib", None)       # as if matplotlib were not installed
    monkeypatch.setattr("sys.argv", ["fairmaterials", "plot", path, str(tmp_path / "v.png")])
    with pytest.raises(SystemExit) as e:
        main()
    assert "needs matplotlib and networkx" in str(e.value) and "optional package" in str(e.value)


def test_add_instance_class_name_ignores_case_and_prefix(doc):
    for name in ("smiles", "SMILES", "mds:SMILES", "mds:smiles"):
        added = add_instance(doc, name, "CCO", new_node=True)["@graph"][-1]
        assert added["@id"] == "mds:SMILES.r1-2" and added["@type"] == "mds:SMILES"   # always the class's real spelling
        assert add_instance(doc, name, "CCO")["@graph"][1]["qudt:value"] == ["CC(=O)O", "CCO"]    # same node either way


def test_add_instance_unknown_class_lists_the_classes(doc):
    with pytest.raises(ValueError) as e:
        add_instance(doc, "Nope", "x")
    assert "No node of class 'Nope'" in str(e.value) and "mds:SMILES" in str(e.value) and "mds:InChI" in str(e.value)


def test_add_instance_class_name_shared_by_two_prefixes(doc):
    doc["@graph"].append({"@id": "cco:S.1", "@type": "cco:SMILES", "mds:row": "r1"})
    with pytest.raises(ValueError) as e:
        add_instance(doc, "smiles", "x")
    assert "matches several classes" in str(e.value)
    assert add_instance(doc, "mds:SMILES", "x", new_node=True)["@graph"][-1]["@type"] == "mds:SMILES"      # the prefix settles it


def test_add_instance_template_without_a_row(doc):
    del doc["@graph"][1]["mds:row"]
    with pytest.raises(ValueError) as e:
        add_instance(doc, "SMILES", "x", new_node=True)              # a separate node needs an id to be built
    assert "no mds:row" in str(e.value)
    assert add_instance(doc, "SMILES", "x", node_id="mds:SMILES.mine")["@graph"][-1]["@id"] == "mds:SMILES.mine"
    assert add_instance(doc, "SMILES", "x")["@graph"][1]["qudt:value"] == ["CC(=O)O", "x"]   # adding a value needs no row


def test_cli_problems_are_one_line(monkeypatch, path, tmp_path):
    for argv, expect in [(["add", path, "Nope", "x"], "No node of class 'Nope'"),
                         (["add", str(tmp_path / "missing.jsonld"), "SMILES", "x"], "No such file"),
                         (["get", path, "Nope"], "No node with @type 'Nope'")]:
        monkeypatch.setattr("sys.argv", ["fairmaterials", *argv])
        with pytest.raises(SystemExit) as e:
            main()
        assert str(e.value).startswith("Error: ") and expect in str(e.value) and "\n" not in str(e.value)


def test_cli_add_accepts_any_capitalization(monkeypatch, capsys, path, tmp_path):
    out = str(tmp_path / "o.jsonld")
    code, text = run(monkeypatch, capsys, "add", path, "smiles", "CC", "UNITLESS", out)
    assert code == 0 and "Added 'CC' to mds:SMILES.r1, which now has 2 values" in text


def exact_class_doc():
    def node(cls, value, **extra):
        return {"@id": f"mds:{cls}.r1", "@type": f"mds:{cls}", "mds:row": "r1", "qudt:value": value, **extra}
    return {"@context": CTX, "@graph": [
        {"@id": "mds:Compound.r1", "@type": "mds:Compound",
         "cco:ont00001879": [{"@id": "mds:SMILES.r1"}, {"@id": "mds:CanonicalSMILES.r1"}, {"@id": "mds:InChI.r1"}, {"@id": "mds:InChIKey.r1"}]},
        node("SMILES", "CCO"), node("CanonicalSMILES", "C(C)O"), node("InChI", "InChI=1S/C2H6O"), node("InChIKey", "LFQSCWFLJHTTHZ"),
        {"@id": "mds:Multi.r1", "@type": ["mds:Sample", "owl:NamedIndividual"], "mds:row": "r1", "qudt:value": "s1"}]}


def test_class_must_match_completely():
    doc = exact_class_doc()
    assert get_value(doc, "smiles", all=True) == ["CCO"]                      # not CanonicalSMILES
    assert get_value(doc, "CanonicalSMILES", all=True) == ["C(C)O"]
    assert get_value(doc, "inchi", all=True) == ["InChI=1S/C2H6O"]            # not InChIKey
    assert get_value(doc, "mds:InChIKey", all=True) == ["LFQSCWFLJHTTHZ"]
    for name in ("smiles", "Smiles", "SMILES", "mds:smiles"):                  # capitalization and prefix do not matter
        assert [n["@id"] for n in list_nodes(doc, name)] == ["mds:SMILES.r1"]
    with pytest.raises(ValueError):
        get_value(doc, "canonical smiles")                                     # a space is part of the name


def test_every_command_uses_the_same_exact_matching():
    doc = exact_class_doc()
    assert list(links(doc, "smiles")) == ["mds:SMILES.r1"]
    assert add_instance(doc, "smiles", "x", new_node=True)["@graph"][-1]["@id"] == "mds:SMILES.r1-2"
    assert add_instance(doc, "inchi", "x", new_node=True)["@graph"][-1]["@type"] == "mds:InChI"
    assert add_instance(doc, "smiles", "x")["@graph"][1]["qudt:value"] == ["CCO", "x"]      # CanonicalSMILES is not touched
    assert add_instance(doc, "inchi", "x")["@graph"][3]["qudt:value"] == ["InChI=1S/C2H6O", "x"]


def test_get_value_sees_nodes_with_several_types():
    doc = exact_class_doc()
    assert get_value(doc, "sample") == "s1"
    assert get_value(doc, "namedindividual") == "s1"


# ------------------------------------------- adding a value to an existing node ---
def test_add_appends_to_the_existing_node(doc):
    before = copy.deepcopy(doc)
    out = add_instance(doc, "smiles", "CCO")
    assert doc == before                                          # the input is not modified
    assert len(out["@graph"]) == 3 and out["@graph"][0] == doc["@graph"][0]    # no new node, no new link
    node = out["@graph"][1]
    assert node["qudt:value"] == ["CC(=O)O", "CCO"]               # a single value became a list
    assert "prov:generatedAtTime" in node                         # the node is stamped with the time of the change
    assert add_instance(out, "smiles", "CCN")["@graph"][1]["qudt:value"] == ["CC(=O)O", "CCO", "CCN"]   # the list grows


def test_add_does_not_repeat_a_value(doc):
    assert add_instance(doc, "SMILES", "CC(=O)O") == doc          # nothing changes, not even the timestamp


def test_add_to_a_blank_value_replaces_it(doc):
    doc["@graph"][1]["qudt:value"] = ""
    assert add_instance(doc, "SMILES", "CCO")["@graph"][1]["qudt:value"] == "CCO"


def test_add_keeps_one_unit_per_node(doc):
    assert add_instance(doc, "SMILES", "x", unit="UNITLESS")["@graph"][1]["qudt:value"] == ["CC(=O)O", "x"]
    with pytest.raises(ValueError) as e:
        add_instance(doc, "SMILES", "x", unit="DEG_C")
    assert "share a unit" in str(e.value)
    del doc["@graph"][1]["qudt:hasUnit"]
    assert add_instance(doc, "SMILES", "x", unit="DEG_C")["@graph"][1]["qudt:hasUnit"] == {"@id": "unit:DEG_C"}


def test_add_with_several_nodes_of_a_class(doc):
    two = add_instance(doc, "SMILES", "CCO", new_node=True)       # now there are two SMILES nodes
    with pytest.raises(ValueError) as e:
        add_instance(two, "SMILES", "x")
    assert "mds:SMILES.r1, mds:SMILES.r1-2" in str(e.value) and "@id" in str(e.value)
    out = add_instance(two, "mds:SMILES.r1-2", "x")               # the exact @id picks the node
    assert next(n for n in out["@graph"] if n["@id"] == "mds:SMILES.r1-2")["qudt:value"] == ["CCO", "x"]


def test_ontology_and_node_id_belong_to_a_new_node(doc):
    with pytest.raises(ValueError):
        add_instance(doc, "SMILES", "x", ontology=True)
    out = add_instance(doc, "SMILES", "x", node_id="mds:SMILES.mine")    # an id means a separate node
    assert len(out["@graph"]) == 4 and out["@graph"][-1]["@id"] == "mds:SMILES.mine"


def test_an_added_value_shows_as_changed_not_added(doc, tmp_path):
    new = add_instance(doc, "SMILES", "CCO")
    d = diff_jsonld(doc, new)
    assert d["added"] == [] and d["changed"] == ["mds:SMILES.r1"] and d["added_links"] == []
    assert get_value(new, "smiles", all=True) == [["CC(=O)O", "CCO"]]
    out = tmp_path / "g.html"
    plot_jsonld(new, str(out), compare_to=doc)
    cmp = embedded(out.read_text(encoding="utf-8"), "fairmaterials-config")["compare"]
    assert cmp["added"] == [] and cmp["changed"] == ["mds:SMILES.r1"]


def test_cli_add_messages(monkeypatch, capsys, path, tmp_path):
    out = str(tmp_path / "o.jsonld")
    _, text = run(monkeypatch, capsys, "add", path, "SMILES", "CCO", "UNITLESS", out)
    assert "Added 'CCO' to mds:SMILES.r1, which now has 2 values" in text
    _, text = run(monkeypatch, capsys, "add", out, "SMILES", "CCO", "UNITLESS", out)      # the output is the input
    assert "already there" in text
    _, text = run(monkeypatch, capsys, "add", out, "SMILES", "CCN", "UNITLESS", out)
    assert "now has 3 values" in text                              # worked out before the file is overwritten
    _, text = run(monkeypatch, capsys, "add", path, "SMILES", "CCO", "UNITLESS", out, "--new-node")
    assert "Added mds:SMILES.r1-2 (value 'CCO')" in text


def test_bundled_viewer_has_the_hooks_plot_needs():
    """plot_jsonld adds a small script to the end of visualizer.html. It uses these names from the viewer's own
    script, so a new version of the viewer has to keep them."""
    from importlib.resources import files
    viewer = files("FAIRmaterials").joinpath("visualizer.html").read_text(encoding="utf-8")
    for name in ["function render(", "let rawGraph", "const els = {", "let nodeTheme", "let hideBlankValuesOn",
                 "const NODE_THEMES", "let currentNodes", "let currentEdges", "toggleShared:", "toggleRelationLabels:",
                 "toggleLiterals:", "toggleFullId:", "hideBlankBtn:", "colorSwatches:", "legendPropertyDot:",
                 "filename:", "</body>"]:
        assert name in viewer, f"the viewer no longer has {name!r}"


def test_bundled_viewer_keeps_nodes_and_camera_in_place():
    """The bundled viewer is the MDS-Onto viewer plus a small marked patch that stops the layout from sliding
    and the camera from changing when a control is toggled. A new viewer version has to keep it (or fix it itself)."""
    from importlib.resources import files
    viewer = files("FAIRmaterials").joinpath("visualizer.html").read_text(encoding="utf-8")
    assert viewer.count("FAIRmaterials patch") == 3
    assert "fit: isFreshLoad" in viewer and "const previousView" in viewer and "network.moveNode(" in viewer
