# CSV to Turtle

`csv2ttl` converts a CSV file of ontology classes into a Turtle (`.ttl`) file that follows MDS-Onto. It follows the same rules as the FAIRmaterials CSV-to-TTL web converter, so the same CSV gives the same Turtle.

```bash
fairmaterials csv2ttl classes.csv          # writes classes.ttl next to the CSV
```

```python
from FAIRmaterials import csv_to_ttl

ttl = csv_to_ttl("classes.csv", "classes.ttl")   # returns the Turtle text and writes the file
```

## An example

A CSV with two classes:

```
class,superclass,definition,altlabel,indomain,studystage
Cell Area,Measurement Information Content Entity,The area of a solar cell,"area, cell size",PVModule,Characterization
Humidity,mds:EnvironmentalCondition,Relative humidity during exposure,"rh, relative humidity","Exposure, Aging",Exposure
```

becomes (shown with `--no-prefixes`, which leaves out the `@prefix` header):

```
mds:CellArea a owl:Class ;
    rdfs:label "CellArea"@en ;
    rdfs:subClassOf cco:ont00001163 ;
    skos:altLabel "Area", "CellSize" ;
    skos:definition "The area of a solar cell"@en ;
    mds:inDomain mdsdom:PVModule ;
    mds:hasStudyStage "Characterization" .

mds:Humidity a owl:Class ;
    rdfs:label "Humidity"@en ;
    rdfs:subClassOf mds:EnvironmentalCondition ;
    skos:altLabel "Rh", "RelativeHumidity" ;
    skos:definition "Relative humidity during exposure"@en ;
    mds:inDomain mdsdom:Exposure  ,
          mdsdom:Aging ;
    mds:hasStudyStage "Exposure" .
```

## The CSV columns

The first row holds the column names. They are matched ignoring capitalization and punctuation, so `Class`, `CLASS` and `Super_Class` all work. Other differences do not: `Class Name` is not `class`.

| Column | Required | What it becomes |
|---|---|---|
| `class` | yes | the class. Used as it is if it already has a prefix (`mds:Size`). Otherwise it is PascalCased and prefixed: `Sample Size` becomes `mds:SampleSize`. A row with an empty class is skipped |
| `superclass` | yes | `rdfs:subClassOf`. See [Superclass names](#superclass-names) |
| `definition` | yes | `skos:definition`, with the language tag |
| `altlabel` | yes | `skos:altLabel`. Several values separated by commas become several labels, each PascalCased: `peak, area` gives `"Peak", "Area"` |
| `label` | no | `rdfs:label`, PascalCased. If the column is missing or empty in a row, the class name is used |
| `indomain` | no | `mds:inDomain`. Each value gets the domain prefix. Several values separated by commas become a list |
| `studystage` | no | `mds:hasStudyStage` |
| any other column | no | an extra triple. The column name is the predicate (with the class prefix, unless it already has a colon) and the cell is the value |

A required column can be empty in a row. That row simply leaves the line out.

## Superclass names

- **A plain name** such as `Person` is looked up among the Common Core Ontologies, ignoring capitalization and also checking their alternative labels. It becomes the real term: `Person` gives `cco:ont00001262`. If it isn't found, it is PascalCased with the class prefix.
- **`cco:` followed by a name**, such as `cco:Person`, gets the same lookup. If it isn't found, it stays under `cco:`.
- **A real code** such as `cco:ont00001262`, or any other prefixed value such as `mds:Size`, is used as it is.
- **`bfo:`, `envo:`, `ro:` and `rxno:` terms** are rewritten to the real OBO term: `ENVO:21001215` becomes `obo:ENVO_21001215`. This applies to the class, superclass, indomain and extra-column values.

## Options

| Flag | Python argument | Default | Effect |
|---|---|---|---|
| `--class-prefix=PREFIX` | `class_prefix` | `mds:` | prefix for class names and for extra-column predicates |
| `--domain-prefix=PREFIX` | `domain_prefix` | `mdsdom:` | prefix for `indomain` values |
| `--lang=TAG` | `lang_tag` | `@en` | language tag on labels and definitions |
| `--no-prefixes` | `include_prefixes=False` | header on | leave out the `@prefix` lines at the top |
| second argument | `output` | the CSV name with `.ttl` (command), none (Python) | file to write |

## What `source` can be in Python

`csv_to_ttl` accepts a file path, the CSV text itself, a list of dicts (one per row), or a pandas DataFrame. Empty cells, `None` and `NaN` all count as empty.

## Good to know

- **Reading the CSV.** The delimiter is detected (comma, tab, `|` or `;`), empty lines are skipped, and a byte-order mark is ignored. A repeated column name gets a number (`Note`, `Note_1`). A row with a different number of fields stops the conversion with an error.
- **The Common Core table.** The names and codes come from a snapshot of the merged Common Core Ontologies file, as in the web converter. It holds 1,603 names for 1,373 terms and does not change when the ontologies change.
- **Values with a colon in extra columns** are written as they are, without quotes, as references. A timestamp such as `2024-01-01T10:00` or a web address would come out unquoted. Put double quotes inside the cell (`"2024-01-01T10:00"`) if you want a text value.
- **Only double quotes are escaped.** The converter does not check that the result is valid Turtle.
