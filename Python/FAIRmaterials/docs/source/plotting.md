# Plot options and colors

`plot` writes either the **graph viewer page** (`.html`) or a **picture** (`.png`, `.svg`, `.pdf`). The options below work for both.

| Flag | Python argument | Default | Effect |
|---|---|---|---|
| `--values` | `show_values=True` | off | draw data values (`qudt:value`, dates, definitions) as boxes on dashed edges |
| `--unit` | `show_unit=True` | off | also draw `qudt:hasUnit` links as grey nodes |
| `--no-edge-labels` | `edge_labels=False` | labels on | hide property names on arrows |
| `--full-id` | `full_id=True` | off | label nodes with the full `@id` instead of `altLabel` |
| `--hide-blank` | `hide_blank=True` | off | remove nodes whose `qudt:value` is `BLANK` |
| `--theme=NAME` | `theme="NAME"` | `red` | node color: `red`, `black` or `blue` |
| `--compare=OLD.jsonld` | `compare_to="OLD.jsonld"` | none | highlight what changed since `OLD` |
| | `title="NAME"` | the file name | name shown in the viewer's top bar (Python only) |

## The viewer page (.html)

For `.html`, FAIRmaterials writes the **MDS-Onto JSON-LD graph viewer with your file already open in it**. Open the file in a browser and the graph is there, with nothing to upload.

The options above only set the **starting state** of the viewer's controls. Every one of them can still be changed in the page: the checkboxes for units, relation labels, data values and full ids, the blank-value filter and the color swatches. The page also has the viewer's own features: searching for nodes, focus mode, clicking a node to see its properties, and exporting a PNG. When you change a control, the nodes that are already on screen keep their arrangement instead of being laid out again.

The page contains the viewer and its libraries, so it **works offline** and can be sent to someone as a single file. The arrows are labeled with the viewer's own readable names for common ontology properties, for example `cco:designatedBy`.

## Highlighting changes

With `--compare`, the viewer page and the pictures both show what changed since an earlier version:

| Color | Meaning |
|---|---|
| green node | added since the old file |
| amber node | changed since the old file: a node that gained a value or a link |
| thick green arrow | new link |

A small key shows the counts. In the viewer page the highlighting stays when you change a control. Removed nodes cannot be drawn because they are not in the new file. They are listed by `diff`.

## Pictures (.png, .svg, .pdf)

Pictures imitate the viewer's style: entities are dots in the theme color, relationships are teal arrows, data values are orange boxes, units are grey, and the background is white. Each group of connected nodes is laid out on its own, and nodes without links are placed in a row below. Pictures need `matplotlib` and `networkx`.

For a picture without any file, call `plot_jsonld(file, output=None, ...)` in a Jupyter notebook:

```python
from FAIRmaterials import plot_jsonld
plot_jsonld("out.jsonld", output=None, show_values=True)   # shown inline, nothing saved
```

Pictures are static, so there is no search or hover and the layout is not draggable. Use the viewer page for that.
