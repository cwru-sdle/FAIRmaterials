# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

# -- Path setup --------------------------------------------------------------
# Tell Sphinx where the code is, so that autodoc can import it.
import os
import sys

sys.path.insert(0, os.path.abspath('../../src'))

from FAIRmaterials import __version__

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = 'FAIRmaterials'
copyright = '2026, Erika Barcelos, Roger H. French, Henry Dirks'
author = 'Erika Barcelos, Roger H. French, Henry Dirks'
release = __version__

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    'myst_parser',            # Markdown pages, and the README included in index.rst
    'sphinx.ext.autodoc',     # the function pages, made from the docstrings
    'sphinx.ext.napoleon',    # reads Google-style docstrings (Args:, Returns:, Raises:)
    'sphinx.ext.viewcode',    # links from the functions to their source code
]

templates_path = ['_templates']
exclude_patterns = []

source_suffix = {
    '.rst': 'restructuredtext',
    '.md': 'markdown',
}

myst_heading_anchors = 4              # lets pages link to headings, e.g. page.md#heading
suppress_warnings = ['myst.header']   # the README starts at a second-level heading, below the logo

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

html_theme = 'furo'
html_static_path = ['_static']
html_css_files = ['custom.css']
html_logo = '_static/logo.png'
html_favicon = '_static/logo-icon.png'
html_theme_options = {
    'sidebar_hide_name': True,          # the logo already carries the name
    'light_css_variables': {
        'color-brand-primary': '#0060b8',
        'color-brand-content': '#0060b8',
        'color-sidebar-background': '#ffffff',          # white, so the white logo box does not show
        'color-sidebar-background-border': '#e5e7eb',
    },
    'dark_css_variables': {
        'color-brand-primary': '#6db3ff',
        'color-brand-content': '#6db3ff',
    },
}
