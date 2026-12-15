# Validation checks

| Check | Level | Catches |
|---|---|---|
| `missing-type` | error | node with no `@type` |
| `duplicate-id` | error | the same `@id` declared more than once |
| `dangling-link` | error | a link to an `mds:`-style node that is not in the file |
| `unknown-prefix` | error | a prefix (such as `foo:`) not declared in `@context` |
| `unknown-unit` | error | a unit not in the `units=` list (Python only, only when you pass `units`) |
| `blank-value` | warning | `qudt:value` is empty or `BLANK` |
| `isolated` | warning | node with no links to or from any other node |
| `mixed-units` | warning | instances of one class that use different units |
| `unknown-class` | warning | an `@type` that is not a class in MDS-Onto (only with `--ontology`) |

Notes:

- Links to things outside the file (ORCID IRIs, `unit:` terms, licenses) are not treated as dangling.
- `isolated` is expected for standalone nodes such as the `LinkedData` provenance node. Review these rather than treating them as failures.
- `mixed-units` compares instances within the file. It does not check unit names against QUDT. For that, pass your own list with `units=`.
- `unknown-class` may also flag types such as `mds:LinkedData` if they are not ontology classes.
