"""Draw a JSON-LD file: the MDS-Onto graph viewer page (.html) or a picture (.png, .svg, .pdf)."""
import json
import os

from .jsonld_manipulation import _as_text, _aslist, _first, _local, diff_jsonld

# -------------------------------------------------------------------- plot ---
# Same colours and styling as the Visualizer.html viewer.
THEMES = {
    "red":   {"background": "#E53E3E", "border": "#B91C1C", "highlightBg": "#F87171"},
    "black": {"background": "#374151", "border": "#111827", "highlightBg": "#4B5563"},
    "blue":  {"background": "#5B6EF5", "border": "#3B4CC7", "highlightBg": "#7B8AFF"},
}
SHARED_KEYS = ("qudt:hasUnit", "qudt:unit")
HIGHLIGHT = {  # colours used when plotting with compare_to
    "added":   {"background": "#16A34A", "border": "#15803D", "highlightBg": "#4ADE80"},
    "changed": {"background": "#F59E0B", "border": "#B45309", "highlightBg": "#FCD34D"},
}
def _build_graph(jsonld, show_values, show_unit, edge_labels, full_id, hide_blank, theme, compare_to):
    """Turn the JSON-LD into styled node and edge lists (shared by the HTML and image outputs).
    Returns (nodes, edges, added, changed)."""
    doc = json.load(open(jsonld)) if isinstance(jsonld, str) else jsonld
    graph = doc["@graph"] if isinstance(doc, dict) else doc
    th = THEMES[theme]
    added = changed = new_links = set()
    if compare_to is not None:
        d = diff_jsonld(compare_to, doc)
        added, changed = set(d["added"]), set(d["changed"])
        new_links = set(d["added_links"])

    if hide_blank:
        graph = [n for n in graph
                 if not any(isinstance(v, str) and v.strip().lower() == "blank"
                            for v in _aslist(n.get("qudt:value")))]
    ids = {n["@id"] for n in graph if n.get("@id")}
    nodes, edges, seen_nodes = [], [], set()
    pair_count = {}

    def smooth(a, b):  # extra edges between the same two nodes get curved, like the viewer
        key = "|".join(sorted((a, b)))
        k = pair_count.get(key, 0)
        pair_count[key] = k + 1
        if k == 0:
            return {"type": "continuous"}
        return {"type": "curvedCW" if k % 2 else "curvedCCW",
                "roundness": min(0.1 + 0.15 * -(-k // 2), 0.8)}

    for n in graph:
        nid = n.get("@id")
        if not nid:
            continue
        alt, rdfs = _first(n.get("skos:altLabel")), _first(n.get("rdfs:label"))
        if nid.startswith("_:"):
            label = alt or rdfs or (_local(n["@type"]) if n.get("@type") else nid)
        elif full_id:
            label = nid
        else:
            label = alt or rdfs or _local(nid)
        c = HIGHLIGHT["added"] if nid in added else HIGHLIGHT["changed"] if nid in changed else th
        props = [[k, "; ".join(_as_text(x) for x in _aslist(v))[:300]] for k, v in n.items()]
        nodes.append({
            "id": nid, "label": str(label), "shape": "dot", "size": 20, "props": props,
            "color": {"background": c["background"], "border": c["border"],
                      "highlight": {"background": c["highlightBg"], "border": c["border"]}},
            "font": {"color": "#1a1c20", "face": "monospace", "size": 14, "strokeWidth": 3, "strokeColor": "#ffffff"}})
        seen_nodes.add(nid)

    # relationships: any property whose value is {"@id": other node}
    for n in graph:
        src = n.get("@id")
        if not src:
            continue
        for key, val in n.items():
            if key in ("@id", "@type", "mds:row"):
                continue
            shared = key in SHARED_KEYS
            if shared and not show_unit:
                continue
            for t in _aslist(val):
                if not (isinstance(t, dict) and t.get("@id")):
                    continue
                tgt = t["@id"]
                if tgt in ids:
                    new = (src, key, tgt) in new_links
                    edges.append({"from": src, "to": tgt, "arrows": "to", "label": key if edge_labels else "",
                                  "title": key, "width": 4 if new else 2.5,
                                  "color": {"color": "#16A34A", "highlight": "#15803D"} if new
                                           else {"color": "#14B8A6", "highlight": "#0F9488"},
                                  "font": {"color": "#15803D" if new else "#0F766E", "size": 10,
                                           "strokeWidth": 3, "strokeColor": "#ffffff"},
                                  "smooth": smooth(src, tgt)})
                elif shared:
                    if tgt not in seen_nodes:
                        nodes.append({"id": tgt, "label": _local(tgt), "shape": "dot", "size": 12,
                                      "color": {"background": "#CBD5E1", "border": "#64748B"},
                                      "font": {"color": "#475569", "face": "monospace", "size": 11,
                                               "strokeWidth": 3, "strokeColor": "#ffffff"}})
                        seen_nodes.add(tgt)
                    edges.append({"from": src, "to": tgt, "arrows": "to", "label": key if edge_labels else "",
                                  "title": key, "width": 1, "color": {"color": "#94A3B8"},
                                  "font": {"color": "#64748B", "size": 9, "strokeWidth": 3, "strokeColor": "#ffffff"},
                                  "smooth": smooth(src, tgt)})

    # data values: plain literals as small orange boxes on dashed edges
    if show_values:
        skip = {"@id", "@type", "mds:row", "skos:altLabel", "skos:note", *SHARED_KEYS}
        for n in graph:
            src = n.get("@id")
            if not src:
                continue
            for key, val in n.items():
                if key in skip:
                    continue
                for v in _aslist(val):
                    if v is None or v == "" or (isinstance(v, dict) and "@id" in v):
                        continue
                    if isinstance(v, (str, int, float, bool)):
                        text = str(v)
                    elif isinstance(v, dict) and "@value" in v:
                        text = str(v["@value"])
                    else:
                        continue
                    if text == "":
                        continue
                    lit_id = f"__lit__{src}__{key}__{text}"
                    if lit_id in seen_nodes:
                        continue
                    seen_nodes.add(lit_id)
                    nodes.append({"id": lit_id, "label": text if len(text) <= 24 else text[:21] + "...",
                                  "title": text, "shape": "box", "size": 9, "margin": 4,
                                  "color": {"background": "#FDE1C0", "border": "#D97706"},
                                  "font": {"color": "#92400E", "face": "monospace", "size": 10}})
                    edges.append({"from": src, "to": lit_id, "label": key, "title": key, "dashes": [2, 3],
                                  "arrows": "", "width": 1, "color": {"color": "#D97706"},
                                  "font": {"color": "#B45309", "size": 8, "strokeWidth": 3, "strokeColor": "#ffffff"},
                                  "smooth": {"type": "continuous"}})
    return nodes, edges, added, changed


IMAGE_EXTS = (".png", ".svg", ".pdf")


class PlotImage(bytes):
    """PNG data returned by ``plot_jsonld(..., output=None)``.

    As the last line of a notebook cell it is shown as a picture. To save it, write it yourself with
    ``open("x.png", "wb").write(img)``."""

    def _repr_png_(self):
        return bytes(self)


def _write_image(nodes, edges, output, added, changed, compare):
    """Draw the same graph with matplotlib (colours as in the HTML page) and save it as PNG/SVG/PDF."""
    try:
        import matplotlib
        matplotlib.use("Agg")  # draw to a file, no screen needed
        import matplotlib.patheffects as pe
        import matplotlib.pyplot as plt
        import networkx as nx
        from matplotlib.lines import Line2D
        from matplotlib.patches import FancyArrowPatch
    except ImportError as e:
        raise ImportError("PNG/SVG/PDF output needs matplotlib and networkx: pip install matplotlib networkx") from e

    G = nx.Graph()
    G.add_nodes_from(n["id"] for n in nodes)
    G.add_edges_from((e["from"], e["to"]) for e in edges)

    # Lay out each connected group on its own, side by side; nodes with no links go in a row below.
    # (One layout for everything would push unconnected nodes far away and squeeze the rest.)
    groups = sorted(nx.connected_components(G), key=len, reverse=True)
    pos, x0, reach = {}, 0.0, 1.0
    for group in (g for g in groups if len(g) > 1):
        r = max(1.0, 0.45 * len(group) ** 0.5)
        local = nx.spring_layout(G.subgraph(group), seed=1, k=3 / len(group) ** 0.5, iterations=300, scale=r)
        for nid, (x, y) in local.items():
            pos[nid] = (x0 + r + x, y)
        x0 += 2 * r + 1.2
        reach = max(reach, r)
    loners = [next(iter(g)) for g in groups if len(g) == 1]
    for i, nid in enumerate(loners):
        pos[nid] = (i * 2.5, -(reach + 1.2))

    xs, ys = [p[0] for p in pos.values()], [p[1] for p in pos.values()]
    clamp = lambda v, lo, hi: max(lo, min(hi, v))
    fig, ax = plt.subplots(figsize=(clamp((max(xs) - min(xs) + 1) * 2.8, 7, 40),
                                    clamp((max(ys) - min(ys) + 1) * 2.8, 6, 40)))
    halo = [pe.withStroke(linewidth=3, foreground="white")]
    radius = {n["id"]: n["size"] * 0.55 for n in nodes if n["shape"] == "dot"}  # in points

    for e in edges:
        (x1, y1), (x2, y2) = pos[e["from"]], pos[e["to"]]
        smooth = e.get("smooth", {})
        rad = {"curvedCW": 1, "curvedCCW": -1}.get(smooth.get("type"), 0) * smooth.get("roundness", 0)
        ax.add_patch(FancyArrowPatch(
            (x1, y1), (x2, y2), arrowstyle="-|>" if e.get("arrows") == "to" else "-", mutation_scale=14,
            lw=e["width"] * 0.85, color=e["color"]["color"], linestyle=(0, (2, 3)) if e.get("dashes") else "-",
            connectionstyle=f"arc3,rad={rad}", shrinkA=radius.get(e["from"], 9) + 1,
            shrinkB=radius.get(e["to"], 9) + 1, zorder=1))
        if e.get("label"):
            mx, my = (x1 + x2) / 2 + 0.5 * rad * (y2 - y1), (y1 + y2) / 2 - 0.5 * rad * (x2 - x1)
            ax.annotate(e["label"], (mx, my), ha="center", va="center", fontsize=6.5,
                        color=e["font"]["color"], path_effects=halo, zorder=2)

    for n in nodes:
        x, y = pos[n["id"]]
        c = n["color"]
        if n["shape"] == "dot":
            r = radius[n["id"]]
            ax.scatter([x], [y], s=(2 * r) ** 2, c=c["background"], edgecolors=c["border"], linewidths=1.2, zorder=3)
            ax.annotate(n["label"], (x, y), xytext=(0, -(r + 3)), textcoords="offset points", ha="center",
                        va="top", fontsize=8.5, family="monospace", color=n["font"]["color"], path_effects=halo, zorder=4)
        else:  # data value
            ax.annotate(n["label"], (x, y), ha="center", va="center", fontsize=6.5, family="monospace",
                        color=n["font"]["color"], zorder=3,
                        bbox=dict(boxstyle="round,pad=0.3", fc=c["background"], ec=c["border"], lw=0.8))

    if compare:
        handles = [Line2D([0], [0], marker="o", ls="", markersize=9, markerfacecolor=HIGHLIGHT[k]["background"],
                          markeredgecolor=HIGHLIGHT[k]["border"], label=f"{name} ({len(ids)})")
                   for k, name, ids in (("added", "new", added), ("changed", "changed", changed))]
        ax.legend(handles=handles, loc="upper left", fontsize=9)

    ax.set_aspect("equal", adjustable="datalim")
    ax.autoscale_view()
    ax.margins(0.12)
    ax.axis("off")
    if output is None:
        import io
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=150, bbox_inches="tight", facecolor="white")
        plt.close(fig)
        return PlotImage(buf.getvalue())
    fig.savefig(output, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    return output


# JavaScript added at the end of the viewer page. It sets the viewer's controls to the chosen options,
# hands the embedded JSON-LD to the viewer's own render() and, with compare_to, recolours what changed.
_BOOT_JS = """
(function () {
  var data = JSON.parse(document.getElementById('fairmaterials-data').textContent);
  var cfg = JSON.parse(document.getElementById('fairmaterials-config').textContent);

  // starting state of the controls (all of them can still be changed in the page)
  els.toggleShared.checked = cfg.showUnit;
  els.toggleRelationLabels.checked = cfg.edgeLabels;
  els.toggleLiterals.checked = cfg.showValues;
  els.toggleFullId.checked = cfg.fullId;
  if (cfg.hideBlank) { hideBlankValuesOn = true; els.hideBlankBtn.classList.add('active'); }
  nodeTheme = cfg.theme;
  els.colorSwatches.forEach(function (b) { b.classList.toggle('active', b.dataset.theme === cfg.theme); });
  if (els.legendPropertyDot) els.legendPropertyDot.style.background = NODE_THEMES[nodeTheme].background;

  // what changed since an earlier version: recolour after every draw
  if (cfg.compare) {
    var added = new Set(cfg.compare.added), changed = new Set(cfg.compare.changed);
    var newLinks = new Set(cfg.compare.added_links.map(function (l) { return l[0] + '\\u0000' + l[2]; }));
    var paint = function (c) { return { background: c.background, border: c.border, highlight: { background: c.highlightBg, border: c.border } }; };
    var drawn = render;
    render = function (d) {
      drawn(d);
      if (currentNodes) {
        currentNodes.update(currentNodes.get()
          .filter(function (n) { return added.has(n.id) || changed.has(n.id); })
          .map(function (n) { return { id: n.id, color: paint(added.has(n.id) ? cfg.colors.added : cfg.colors.changed) }; }));
      }
      if (currentEdges) {
        currentEdges.update(currentEdges.get()
          .filter(function (e) { return newLinks.has(e.from + '\\u0000' + e.to); })
          .map(function (e) { return { id: e.id, width: 4, color: { color: '#16A34A', highlight: '#15803D' } }; }));
      }
    };
    var key = document.createElement('div');
    key.style.cssText = 'position:fixed;left:20px;bottom:98px;z-index:30;font:12px system-ui,sans-serif;color:#1a1c20;' +
      'background:#fff;border:1px solid #d9dce1;border-radius:6px;padding:6px 10px';
    key.innerHTML = '<span style="color:' + cfg.colors.added.background + '">&#9679;</span> new (' + added.size + ') &nbsp; ' +
      '<span style="color:' + cfg.colors.changed.background + '">&#9679;</span> changed (' + changed.size + ')';
    document.body.appendChild(key);
  }

  rawGraph = data;
  els.filename.textContent = cfg.title;
  render(rawGraph);
})();
"""


def _json_for_script(obj):
    """JSON that is safe inside a <script> element: no raw '<', so '</script>' in the data cannot end it."""
    return json.dumps(obj, ensure_ascii=False).replace("<", "\\u003c").replace("\u2028", "\\u2028").replace("\u2029", "\\u2029")


def _write_viewer(jsonld, output, show_values, show_unit, edge_labels, full_id, hide_blank, theme, compare_to, title):
    """Write the MDS-Onto graph viewer (visualizer.html) with this JSON-LD already open in it."""
    from importlib.resources import files

    if theme not in THEMES:
        raise ValueError(f"theme must be one of {sorted(THEMES)}, not {theme!r}")
    doc = json.load(open(jsonld, encoding="utf-8")) if isinstance(jsonld, (str, os.PathLike)) else jsonld
    if title is None:
        title = os.path.basename(str(jsonld)) if isinstance(jsonld, (str, os.PathLike)) else "graph"

    compare = None
    if compare_to is not None:
        d = diff_jsonld(compare_to, doc)
        compare = {"added": d["added"], "changed": d["changed"], "added_links": [list(x) for x in d["added_links"]]}
    config = {"title": title, "showValues": bool(show_values), "showUnit": bool(show_unit),
              "edgeLabels": bool(edge_labels), "fullId": bool(full_id), "hideBlank": bool(hide_blank),
              "theme": theme, "compare": compare,
              "colors": {"added": HIGHLIGHT["added"], "changed": HIGHLIGHT["changed"]}}

    page = files(__package__).joinpath("visualizer.html").read_text(encoding="utf-8")
    block = (f'<script type="application/ld+json" id="fairmaterials-data">{_json_for_script(doc)}</script>\n'
             f'<script type="application/json" id="fairmaterials-config">{_json_for_script(config)}</script>\n'
             f'<script>{_BOOT_JS}</script>\n')
    i = page.rindex("</body>")
    with open(output, "w", encoding="utf-8") as f:
        f.write(page[:i] + block + page[i:])


def plot_jsonld(jsonld, output="graph.html", show_values=False, show_unit=False,
                edge_labels=True, full_id=False, hide_blank=False, theme="red", compare_to=None, title=None):
    """Draw the JSON-LD as a graph.

    Args:
        jsonld: The JSON-LD, as a file path or a dict.
        output: The file to write. ``".html"`` writes the MDS-Onto graph viewer with your file already open in it.
            It works offline and has its own search, focus mode and PNG export. ``".png"``, ``".svg"`` or
            ``".pdf"`` writes a picture and needs matplotlib and networkx. ``None`` writes nothing and returns the
            PNG as data, which a notebook shows inline.
        show_values: Also draw data values (``qudt:value``, dates, definitions) as boxes.
        show_unit: Also draw ``qudt:hasUnit`` links, as grey nodes.
        edge_labels: Write the property name on each relationship arrow.
        full_id: Label nodes with the full ``@id`` instead of ``altLabel`` or the short name.
        hide_blank: Drop nodes whose ``qudt:value`` is ``BLANK``.
        theme: The node color: ``"red"``, ``"black"`` or ``"blue"``.
        compare_to: An earlier version of the file. Nodes added since then are drawn green, changed nodes amber,
            and new links green.
        title: The name shown in the viewer's top bar. Defaults to the file name.

    For ``.html`` output these options only set the starting state of the viewer's controls. Every one of them
    can still be changed in the page.

    Returns:
        The output path, or a :class:`PlotImage` with the PNG data when ``output`` is ``None``.

    Raises:
        ValueError: If ``theme`` is not one of the three themes.
        ImportError: For picture output, if matplotlib and networkx are not installed."""
    if output is None or str(output).lower().endswith(IMAGE_EXTS):
        nodes, edges, added, changed = _build_graph(jsonld, show_values, show_unit, edge_labels, full_id,
                                                    hide_blank, theme, compare_to)
        return _write_image(nodes, edges, output, added, changed, compare_to is not None)
    _write_viewer(jsonld, output, show_values, show_unit, edge_labels, full_id, hide_blank, theme, compare_to, title)
    return output
