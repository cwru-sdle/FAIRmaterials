"""Tests for csv_to_ttl. The expected Turtle in GOLDEN comes from the original JavaScript converter
(the FAIRmaterials CSV-to-TTL web page), so these tests check that the Python port gives the same result."""
import pytest

from FAIRmaterials import csv_to_ttl
from FAIRmaterials.cli import main

FULL_CSV = 'Class,Super Class,Definition,Alt_Label,Label,In Domain,Study Stage,mds:unit,Note\nSample Size,Person,"A ""quoted"" size",peak area,,"Raster, Formulation",Exposure,unit:MM,hello\nmds:Size,cco:Measurement Information Content Entity,,,,ENVO:21001215,,,\nWater,bfo:BFO_0000001,Plain water,"w, v, u",Water Thing,,,,"""already quoted"""\nheat flow,not a cco term,x,,,"ro:0002233, Plain",,,\n,ignored,row without a class,,,,,,\nTime Stamp,cco:ont00001262,def,,,,,,2024-01-01T10:00\n'
MINIMAL_CSV = 'class,superclass,definition,altlabel\nThing,,,\nOther thing,Name,d,x y\n'

GOLDEN = {
    "full": 'mds:SampleSize a owl:Class ;\n    rdfs:label "SampleSize"@en ;\n    rdfs:subClassOf cco:ont00001262 ;\n    skos:altLabel "PeakArea" ;\n    skos:definition "A \\"quoted\\" size"@en ;\n    mds:inDomain mdsdom:Raster  ,\n          mdsdom:Formulation ;\n    mds:hasStudyStage "Exposure" ;\n    mds:unit unit:MM ;\n    mds:Note "hello" .\n\nmds:Size a owl:Class ;\n    rdfs:label "Size"@en ;\n    rdfs:subClassOf cco:ont00001163 ;\n    mds:inDomain obo:ENVO_21001215 .\n\nmds:Water a owl:Class ;\n    rdfs:label "WaterThing"@en ;\n    rdfs:subClassOf obo:BFO_0000001 ;\n    skos:altLabel "W", "V", "U" ;\n    skos:definition "Plain water"@en ;\n    mds:Note "already quoted" .\n\nmds:HeatFlow a owl:Class ;\n    rdfs:label "HeatFlow"@en ;\n    rdfs:subClassOf mds:NotACcoTerm ;\n    skos:definition "x"@en ;\n    mds:inDomain obo:RO_0002233  ,\n          mdsdom:Plain .\n\nmds:TimeStamp a owl:Class ;\n    rdfs:label "TimeStamp"@en ;\n    rdfs:subClassOf cco:ont00001262 ;\n    skos:definition "def"@en ;\n    mds:Note 2024-01-01T10:00 .\n',
    "options": 'ex:SampleSize a owl:Class ;\n    rdfs:label "SampleSize"@fr ;\n    rdfs:subClassOf cco:ont00001262 ;\n    skos:altLabel "PeakArea" ;\n    skos:definition "A \\"quoted\\" size"@fr ;\n    mds:inDomain d:Raster  ,\n          d:Formulation ;\n    mds:hasStudyStage "Exposure" ;\n    mds:unit unit:MM ;\n    ex:Note "hello" .\n\nmds:Size a owl:Class ;\n    rdfs:label "Size"@fr ;\n    rdfs:subClassOf cco:ont00001163 ;\n    mds:inDomain obo:ENVO_21001215 .\n\nex:Water a owl:Class ;\n    rdfs:label "WaterThing"@fr ;\n    rdfs:subClassOf obo:BFO_0000001 ;\n    skos:altLabel "W", "V", "U" ;\n    skos:definition "Plain water"@fr ;\n    ex:Note "already quoted" .\n\nex:HeatFlow a owl:Class ;\n    rdfs:label "HeatFlow"@fr ;\n    rdfs:subClassOf ex:NotACcoTerm ;\n    skos:definition "x"@fr ;\n    mds:inDomain obo:RO_0002233  ,\n          d:Plain .\n\nex:TimeStamp a owl:Class ;\n    rdfs:label "TimeStamp"@fr ;\n    rdfs:subClassOf cco:ont00001262 ;\n    skos:definition "def"@fr ;\n    ex:Note 2024-01-01T10:00 .\n',
    "minimal": 'mds:Thing a owl:Class ;\n    rdfs:label "Thing"@en .\n\nmds:OtherThing a owl:Class ;\n    rdfs:label "OtherThing"@en ;\n    rdfs:subClassOf cco:ont00000003 ;\n    skos:altLabel "XY" ;\n    skos:definition "d"@en .\n',
}


def test_matches_the_web_converter():
    assert csv_to_ttl(FULL_CSV, include_prefixes=False) == GOLDEN["full"]


def test_options_match_the_web_converter():
    out = csv_to_ttl(FULL_CSV, class_prefix="ex:", domain_prefix="d:", lang_tag="@fr", include_prefixes=False)
    assert out == GOLDEN["options"]
    assert csv_to_ttl(MINIMAL_CSV, include_prefixes=False) == GOLDEN["minimal"]


def test_prefix_header():
    out = csv_to_ttl(MINIMAL_CSV)
    lines = out.split("\n")
    assert lines[0] == "@prefix cco: <https://www.commoncoreontologies.org/> ."
    assert lines[14] == "@prefix prov: <http://www.w3.org/ns/prov#> ."
    assert lines[15] == "" and out.endswith(GOLDEN["minimal"])
    assert not csv_to_ttl(MINIMAL_CSV, include_prefixes=False).startswith("@prefix")


def test_what_the_rules_do():
    out = csv_to_ttl(FULL_CSV, include_prefixes=False)
    assert "mds:SampleSize a owl:Class ;" in out                       # PascalCase + class prefix
    assert "rdfs:subClassOf cco:ont00001262 ;" in out                  # "Person" looked up in the CCO table
    assert "rdfs:subClassOf cco:ont00001163 ;" in out                  # "cco:Measurement Information Content Entity"
    assert "rdfs:subClassOf mds:NotACcoTerm ;" in out                  # unknown name falls back to the class prefix
    assert "mds:inDomain obo:ENVO_21001215 ." in out                   # ENVO term moved to the obo: prefix
    assert 'skos:altLabel "W", "V", "U" ;' in out                      # several altlabels, each quoted
    assert 'mds:inDomain mdsdom:Raster  ,\n          mdsdom:Formulation ;' in out   # several domains: an object list
    assert 'skos:definition "A \\"quoted\\" size"@en' in out           # quotes escaped
    assert 'rdfs:label "WaterThing"@en' in out                         # label column, PascalCased
    assert 'rdfs:label "Size"@en' in out                               # no label: the class name
    assert "row without a class" not in out                            # a row without a class is skipped
    assert "mds:unit unit:MM" in out and 'mds:Note "hello"' in out     # extra columns become triples


def test_required_columns_are_checked():
    with pytest.raises(ValueError) as e:
        csv_to_ttl("class,superclass\nA,B\n")
    assert "definition, altlabel" in str(e.value)


def test_column_names_ignore_case_and_punctuation():
    a = csv_to_ttl("CLASS,Super_Class,DEFINITION,Alt Label\nA,B,c,d\n", include_prefixes=False)
    b = csv_to_ttl("class,superclass,definition,altlabel\nA,B,c,d\n", include_prefixes=False)
    assert a == b
    with pytest.raises(ValueError):      # "Class Name" is not "class": only case and punctuation are ignored
        csv_to_ttl("Class Name,superclass,definition,altlabel\nA,B,c,d\n")


def test_malformed_csv_is_reported():
    with pytest.raises(ValueError) as e:
        csv_to_ttl("class,superclass,definition,altlabel\nA,B\n")
    assert "Too few fields" in str(e.value)
    with pytest.raises(ValueError) as e:
        csv_to_ttl('class,superclass,definition,altlabel\n"A,B,c,d\n')
    assert "CSV parse error" in str(e.value)


@pytest.mark.parametrize("delimiter", [";", "\t", "|"])
def test_other_delimiters_are_detected(delimiter):
    rows = [["class", "superclass", "definition", "altlabel"], ["A", "Person", "d", "x"]]
    text = "\n".join(delimiter.join(r) for r in rows) + "\n"
    assert "mds:A a owl:Class ;" in csv_to_ttl(text, include_prefixes=False)


def test_file_with_bom_crlf_and_multiline_cell(tmp_path):
    path = tmp_path / "c.csv"
    path.write_bytes('\ufeffclass,superclass,definition,altlabel\r\nA,Person,"two\r\nlines",x\r\n\r\n'.encode("utf-8"))
    out = csv_to_ttl(path, tmp_path / "c.ttl")
    assert (tmp_path / "c.ttl").read_bytes().decode("utf-8") == out    # written exactly, newlines untouched
    assert out.count(" a owl:Class") == 1 and "two\r\nlines" in out


def test_list_of_dicts_and_dataframe_input():
    rows = [{"class": "A b", "superclass": "Person", "definition": "d", "altlabel": None, "note": float("nan")}]
    out = csv_to_ttl(rows, include_prefixes=False)
    assert out.startswith("mds:AB a owl:Class ;") and "mds:note" not in out and "skos:altLabel" not in out
    pd = pytest.importorskip("pandas")
    assert csv_to_ttl(pd.DataFrame(rows), include_prefixes=False) == out


def test_repeated_column_names_stay_apart():
    out = csv_to_ttl("class,superclass,definition,altlabel,Note,Note\nA,B,c,d,one,two\n", include_prefixes=False)
    assert 'mds:Note "one"' in out and 'mds:Note_1 "two"' in out


def run(monkeypatch, capsys, *argv):
    monkeypatch.setattr("sys.argv", ["fairmaterials", *argv])
    try:
        main()
        code = 0
    except SystemExit as e:
        code = e.code or 0
    return code, capsys.readouterr().out


def test_cli_csv2ttl(monkeypatch, capsys, tmp_path):
    src = tmp_path / "classes.csv"
    src.write_text(FULL_CSV, encoding="utf-8")
    code, text = run(monkeypatch, capsys, "csv2ttl", str(src))
    assert code == 0 and "classes.ttl (5 classes)" in text            # default output name: the input name with .ttl
    assert (tmp_path / "classes.ttl").read_text(encoding="utf-8").endswith(GOLDEN["full"])
    out = tmp_path / "x.ttl"
    run(monkeypatch, capsys, "csv2ttl", str(src), str(out), "--no-prefixes", "--class-prefix=ex:", "--domain-prefix=d:", "--lang=@fr")
    assert out.read_text(encoding="utf-8") == GOLDEN["options"]


def test_cli_csv2ttl_error_exit(monkeypatch, tmp_path):
    src = tmp_path / "bad.csv"
    src.write_text("class,superclass\nA,B\n", encoding="utf-8")
    monkeypatch.setattr("sys.argv", ["fairmaterials", "csv2ttl", str(src)])
    with pytest.raises(SystemExit) as e:
        main()
    assert "missing required column" in str(e.value)
