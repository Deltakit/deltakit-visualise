# Configuration file for the Sphinx documentation builder.
#
# This file only contains a selection of the most common options. For a full
# list see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

from __future__ import annotations

from importlib.metadata import version as package_version

# -- Project information -----------------------------------------------------

project = "deltakit-visualise"
version = package_version("deltakit-visualise")
copyright = "2020-2026, Riverlane"  # noqa: A001
author = "Riverlane Ltd and contributors"

# -- General configuration ---------------------------------------------------

# Add any Sphinx extension module names here, as strings. They can be
# extensions coming with Sphinx (named 'sphinx.ext.*') or your custom
# ones.
extensions = [
    "myst_nb",
    "sphinx.ext.autosectionlabel",
    "sphinx.ext.mathjax",
    "sphinx_design",
]
templates_path = ["_templates"]
myst_enable_extensions = [
    "colon_fence",
    "dollarmath",
    "amsmath",
    "substitution",
]
# Generate GitHub-style anchors for headings, so `[text](#some-heading)` links
# resolve both on GitHub and in the built docs.
myst_heading_anchors = 3

# Show notebook pages with the outputs they were saved with. Running them needs
# the JavaScript frontend of the visualiser, which this minimal build does not
# set up.
nb_execution_mode = "off"

autosectionlabel_prefix_document = True

# List of patterns, relative to source directory, that match files and
# directories to ignore when looking for source files.
# This pattern also affects html_static_path and html_extra_path.
exclude_patterns = [
    "Thumbs.db",
    ".DS_Store",
    "_build",
    # Copies of the main Deltakit site's contributing guide and policies. GitHub shows them on
    # this repository's pages, but the site links to the main site's guide instead.
    "CONTRIBUTING.md",
    "CODE_OF_CONDUCT.md",
    "RELEASE.md",
    "SECURITY.md",
]

# The name of the Pygments (syntax highlighting) style to use.
pygments_style = "sphinx"

# Title for name link at the top of the documentation home page.
html_title = f"{project} v{version}"

# Favicon setup:
# https://www.sphinx-doc.org/en/master/usage/configuration.html#confval-html_favicon
html_favicon = "logo/deltakit_favicon.png"

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.
html_permalinks_icon = "<span>#</span>"
html_theme = "sphinxawesome_theme"

# no link to an *.rst source
html_show_sourcelink = False

# Theme options are theme-specific and customise the look and feel of a theme
# further.  For a list of options available for each theme, see the
# documentation at https://www.sphinx-doc.org/en/master/usage/theming.html.
html_theme_options = {
    "logo_light": "logo/deltakit_favicon.png",
    "logo_dark": "logo/deltakit_favicon.png",
}

# Configure MathJax v3
mathjax3_config = {
    "tex": {
        "packages": {"[+]": ["physics"]}  # Add the physics package
    },
    "loader": {
        "load": ["[tex]/physics"]  # Load physics extension
    },
}

highlight_language = "python3"
