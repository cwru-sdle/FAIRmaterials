# Limitations

- **`add` needs an existing node.** The class must already appear in the file, because the value is added to that node. A separate node (`--new-node`) copies `mds:row`, `creator` and the parent link from it. Adding the first node of a class is not supported yet.
- **Blank definitions are copied.** Without `--ontology`, a separate node gets the existing node's `skos:definition`, which may be empty.
- **A node has one time.** Adding a value to a node replaces its `prov:generatedAtTime` with the time of the change. The time of each value is not stored separately.
- **Naming the output file** with `add` requires also giving a unit, because the arguments are positional.
- **Units are not checked against the QUDT list.** Use `units=` in Python to provide an allowed list.
- **Flat `@graph` only.** Nodes nested inside other nodes are not flattened.
- **Edge labels in pictures are raw property names**, such as `cco:ont00001879`, because pictures use no label dictionary. The viewer page shows readable names.
- **The ontology features** (`--ontology`, `show`) depend on FAIRLinked and `rdflib` and need an internet connection unless you pass a local file.
