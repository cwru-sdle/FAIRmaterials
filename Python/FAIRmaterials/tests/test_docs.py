"""Checks of the documentation sources and of pyproject.toml that need no Sphinx and no Poetry.

They cannot show that the HTML builds. They catch the mistakes that break it: a page missing from the contents,
a link or heading anchor that points nowhere, an autodoc target that cannot be imported, a conf.py that fails,
and a pyproject.toml that no longer follows the layout `poetry new` writes.
"""
import importlib
import os
import re
import tomllib
from pathlib import Path

import FAIRmaterials

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs" / "source"
PAGES = sorted(SOURCE.glob("*.md")) + sorted(SOURCE.glob("*.rst"))


def toctree_entries(path):
    """The document names listed in the toctree directives of an .rst file."""
    entries, inside = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(".. toctree::"):
            inside = True
            continue
        if inside:
            if line.strip() == "" or line.startswith("   :"):
                continue
            if line.startswith("   "):
                entries.append(line.strip())
            else:
                inside = False
    return entries


def slug(heading):
    """The anchor MyST gives a heading: lower case, spaces to hyphens, punctuation removed."""
    heading = heading.replace("`", "").strip().lower().replace(" ", "-")
    return re.sub(r"[^\w\-]", "", heading)


def headings(path):
    found, fenced = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
        m = None if fenced else re.match(r"^#{1,4} (.+)$", line)
        if m:
            found.append(slug(m.group(1)))
    return found


def links(path):
    """(target, is_image) for every Markdown link outside code blocks."""
    out, fenced = [], False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("```"):
            fenced = not fenced
            continue
        if not fenced:
            for m in re.finditer(r"(!?)\[[^\]]*\]\(([^)\s]+)\)", line):
                out.append((m.group(2), m.group(1) == "!"))
    return out


def test_conf_py_runs():
    here = os.getcwd()
    os.chdir(SOURCE)                                   # Sphinx runs conf.py from its own folder
    try:
        namespace = {"__file__": str(SOURCE / "conf.py")}
        exec(compile((SOURCE / "conf.py").read_text(encoding="utf-8"), "conf.py", "exec"), namespace)
    finally:
        os.chdir(here)
    assert namespace["project"] == "FAIRmaterials" and namespace["release"] == FAIRmaterials.__version__
    assert namespace["html_theme"] == "furo" and "myst_parser" in namespace["extensions"]
    assert "sphinx.ext.autodoc" in namespace["extensions"] and "sphinx.ext.napoleon" in namespace["extensions"]
    for name in ("html_logo", "html_favicon"):
        assert (SOURCE / namespace[name]).exists()
    assert all((SOURCE / "_static" / f).exists() for f in namespace["html_css_files"])


def test_index_includes_the_readme():
    index = (SOURCE / "index.rst").read_text(encoding="utf-8")
    assert ".. include:: ../../README.md" in index and ":parser: myst_parser.sphinx_" in index
    assert (SOURCE / "../../README.md").resolve().exists()


def test_every_toctree_entry_exists_and_every_page_is_listed():
    listed = set()
    for rst in SOURCE.glob("*.rst"):
        for name in toctree_entries(rst):
            assert (SOURCE / f"{name}.md").exists() or (SOURCE / f"{name}.rst").exists(), f"{rst.name} lists {name}"
            listed.add(name)
    for page in PAGES:
        if page.name != "index.rst":
            assert page.stem in listed, f"{page.name} is not in any toctree (Sphinx would warn)"


def test_autodoc_targets_can_be_imported_and_documented():
    modules = re.findall(r"^\.\. automodule:: (\S+)", (SOURCE / "FAIRmaterials.rst").read_text(encoding="utf-8"), re.M)
    assert "FAIRmaterials" in modules and len(modules) >= 6
    for name in modules:
        importlib.import_module(name)
    for name in FAIRmaterials.__all__:                  # every public function needs a docstring for the API pages
        assert getattr(FAIRmaterials, name).__doc__, f"{name} has no docstring"


def test_markdown_links_and_anchors_resolve():
    for page in sorted(SOURCE.glob("*.md")):
        for target, is_image in links(page):
            if target.startswith(("http://", "https://", "mailto:")):
                continue
            path, _, anchor = target.partition("#")
            destination = page if path == "" else (page.parent / path)
            assert destination.exists(), f"{page.name} links to missing {target}"
            if anchor and destination.suffix == ".md":
                assert anchor in headings(destination), f"{page.name} links to missing anchor {target}"


def test_headings_do_not_skip_levels():
    for page in sorted(SOURCE.glob("*.md")):
        previous, fenced = 0, False
        for number, line in enumerate(page.read_text(encoding="utf-8").splitlines(), 1):
            if line.startswith("```"):
                fenced = not fenced
            m = None if fenced else re.match(r"^(#+) ", line)
            if m:
                assert len(m.group(1)) <= previous + 1, f"{page.name}:{number} skips a heading level"
                previous = len(m.group(1))


def test_readme_links_point_at_pages_that_exist():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    base = "https://fairmaterials.readthedocs.io/en/latest/"
    for target in re.findall(re.escape(base) + r"(\S+?)[)\s>]", readme):
        if target.endswith(".html"):
            name = target[:-5]
            assert (SOURCE / f"{name}.md").exists() or (SOURCE / f"{name}.rst").exists(), f"README links to {target}"
        else:
            assert (SOURCE / target).exists(), f"README links to {target}"


def test_pyproject_follows_the_poetry_new_layout():
    data = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    project = data["project"]
    for key in ("name", "version", "description", "authors", "readme", "requires-python", "dependencies"):
        assert key in project, f"[project] has no {key}"
    assert all({"name", "email"} <= set(a) for a in project["authors"])              # {name = ..., email = ...}
    assert project["name"] == "FAIRmaterials" and project["readme"] == "README.md"
    assert project["version"] == FAIRmaterials.__version__                            # one version, in two places
    assert project["requires-python"] == ">=3.12"
    assert project["scripts"] == {"fairmaterials": "FAIRmaterials.cli:main"}
    assert data["tool"]["poetry"]["packages"] == [{"include": "FAIRmaterials", "from": "src"}]
    assert data["build-system"] == {"requires": ["poetry-core>=2.0.0,<3.0.0"], "build-backend": "poetry.core.masonry.api"}
    dev = data["tool"]["poetry"]["group"]["dev"]["dependencies"]
    assert {"pytest", "sphinx", "myst-parser", "furo", "twine"} <= set(dev)
    assert (ROOT / "src" / "FAIRmaterials" / "__init__.py").exists() and (ROOT / "LICENSE").exists()
