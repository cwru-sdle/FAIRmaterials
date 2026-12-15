# Expected data format

The tools expect the layout used by your MDS-Onto files: **one flat `@graph`**, where every entry has an `@id` and an `@type`, links to other nodes are written as `{"@id": "..."}`, and data values are plain properties.

```json
{
  "@context": {
    "mds": "https://cwrusdle.bitbucket.io/files/MDS_Onto/index-en.html#",
    "cco": "https://www.commoncoreontologies.org/",
    "qudt": "http://qudt.org/schema/qudt/",
    "unit": "https://qudt.org/vocab/unit/",
    "skos": "http://www.w3.org/2004/02/skos/core#"
  },
  "@graph": [
    {
      "@id": "mds:Compound.ml980047454",
      "@type": "mds:Compound",
      "cco:ont00001879": [ { "@id": "mds:SMILES.ml980047454" } ]
    },
    {
      "@id": "mds:SMILES.ml980047454",
      "@type": "mds:SMILES",
      "mds:row": "ml980047454",
      "qudt:value": "CC(=O)CC(=O)O",
      "qudt:hasUnit": { "@id": "unit:UNITLESS" },
      "skos:altLabel": "SMILES"
    }
  ]
}
```

Properties the tools rely on:

| Property | Used for |
|---|---|
| `@id`, `@type` | identifying nodes and matching classes |
| `qudt:value` | `get`, `find`, `validate`, plot data values |
| `qudt:hasUnit` | units on new instances, unit checks |
| `mds:row` | building the `@id` of new instances |
| `skos:altLabel` | node labels in the plot |
