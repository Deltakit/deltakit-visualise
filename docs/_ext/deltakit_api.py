# (c) Copyright Riverlane 2025-2026. All rights reserved.
"""Sphinx extension that builds the deltakit-visualise API reference.

Every public module of ``deltakit_visualise`` gets a page, and so does every public class and
function. An object re-exported by several modules is documented once, in the module users import
it from, and linked from the others. Objects re-exported from other packages, such as the
deltakit-compile pipelines the visualiser extends, are linked rather than copied.

A class page documents the public methods and attributes the class defines, then those it inherits
from our own base classes, then those it inherits from its *first-level* xDSL bases: the first xDSL
class met on each path up the bases, such as ``ModulePass``. What xDSL defines higher up is left to
the xDSL documentation, which each base class name links to. Members inherited from deltakit-compile
classes are left to the deltakit-compile documentation in the same way.

Python names are long, so the pages are laid out to fit them: a signature too long for one line
puts each parameter on a line of its own, and a dotted page title wraps after its dots.
"""

from __future__ import annotations

import ast
import dataclasses
import functools
import importlib
import importlib.util
import inspect
import pkgutil
import re
from collections import defaultdict
from typing import TYPE_CHECKING, Any, Final

from sphinx import addnodes
from sphinx.ext.napoleon.docstring import GoogleDocstring
from sphinx.pycode import ModuleAnalyzer
from sphinx.util.docutils import SphinxDirective
from sphinx.util.parsing import nested_parse_to_nodes

if TYPE_CHECKING:
    from types import ModuleType

    from docutils.nodes import Node, document
    from sphinx.application import Sphinx
    from sphinx.config import Config

PACKAGE: Final[str] = "deltakit_visualise"


def _origin(obj: object) -> str:
    return (getattr(obj, "__module__", None) or "").split(".")[0]


def _is_private(dotted_name: str) -> bool:
    return any(part.startswith("_") for part in dotted_name.split("."))


# -- Modules ---------------------------------------------------------------------------------------


def _public_modules() -> list[ModuleType]:
    root = importlib.import_module(PACKAGE)
    names = [info.name for info in pkgutil.walk_packages(root.__path__, f"{PACKAGE}.")]
    return [root, *(importlib.import_module(n) for n in names if not _is_private(n))]


def _exports(module: ModuleType) -> dict[str, Any]:
    """What ``module`` offers: its ``__all__`` or, without one, what it defines itself."""
    if hasattr(module, "__all__"):
        return {name: getattr(module, name) for name in module.__all__}
    try:
        attr_docs = ModuleAnalyzer.for_module(module.__name__).find_attr_docs()
    except Exception:  # A module without source just has no documented data.
        attr_docs = {}
    documented_data = {name for namespace, name in attr_docs if not namespace}
    return {
        name: obj
        for name, obj in vars(module).items()
        if not name.startswith("_")
        and (
            name in documented_data
            or (
                (inspect.isclass(obj) or inspect.isfunction(obj))
                and obj.__module__ == module.__name__
            )
        )
    }


def _import_sources(module: ModuleType) -> dict[str, str]:
    """The full name each ``from ... import`` at the top of ``module`` binds a name to."""
    try:
        tree = ast.parse(inspect.getsource(module))
    except (OSError, TypeError):
        return {}
    sources = {}
    for node in tree.body:
        if isinstance(node, ast.ImportFrom):
            relative = "." * node.level + (node.module or "")
            source = importlib.util.resolve_name(relative, module.__package__)
            for alias in node.names:
                sources[alias.asname or alias.name] = f"{source}.{alias.name}"
    return sources


def _inventory() -> dict[str, dict[str, list[str]]]:
    """For each public module, what its page documents and what it links to."""
    modules = _public_modules()
    exports = {module.__name__: _exports(module) for module in modules}
    imported = {module.__name__: _import_sources(module) for module in modules}
    is_package = {module.__name__: hasattr(module, "__path__") for module in modules}

    # A class or function exported from several modules is documented in its defining module if
    # that is public, and otherwise in a re-exporting module, preferring modules to packages:
    # ``SpacetimePipeline`` is documented in ``pipelines.spacetime``, which defines it, and linked
    # from the top-level package, which re-exports it.
    exporters: dict[int, list[str]] = defaultdict(list)
    for module_name, names in exports.items():
        for obj in names.values():
            exporters[id(obj)].append(module_name)

    def home(obj: object) -> str:
        candidates = exporters[id(obj)]
        if obj.__module__ in candidates:
            return obj.__module__
        return min(candidates, key=lambda m: (is_package[m], m.count("."), m))

    inventory = {}
    for module_name, names in exports.items():
        entry: dict[str, list[str]] = {
            "modules": [m for m in exports if m.rpartition(".")[0] == module_name],
            "classes": [],
            "functions": [],
            "data": [],
            "links": [],
        }
        for name, obj in names.items():
            # Link what comes from another package under the name the module imports it by,
            # rather than the private module that defines it.
            source = imported[module_name].get(name, "")
            if source and source.split(".")[0] != PACKAGE:
                entry["links"].append(source)
            elif not (inspect.isclass(obj) or inspect.isfunction(obj)):
                entry["data"].append(name)
            elif _origin(obj) != PACKAGE:
                entry["links"].append(f"{obj.__module__}.{obj.__qualname__}")
            elif home(obj) != module_name:
                entry["links"].append(f"{home(obj)}.{name}")
            else:
                entry["classes" if inspect.isclass(obj) else "functions"].append(name)
        inventory[module_name] = entry
    return inventory


def _add_inventory(_app: Sphinx, config: Config) -> None:
    config.autosummary_context = {**config.autosummary_context, "api_modules": _inventory()}


# -- Classes ---------------------------------------------------------------------------------------


def first_xdsl_bases(cls: type) -> list[type]:
    """The xDSL classes reached first on every path up from ``cls`` through our own classes."""
    found: list[type] = []
    pending, seen = list(cls.__bases__), set()
    while pending:
        base = pending.pop(0)
        if base in seen:
            continue
        seen.add(base)
        if _origin(base) == "xdsl":
            found.append(base)
        elif _origin(base) == PACKAGE:
            pending.extend(base.__bases__)
    return found


def _injected_by_xdsl(value: object) -> bool:
    """Whether ``value`` is a method xDSL's decorators wrote onto our class."""
    func = getattr(value, "__func__", value)
    return inspect.isfunction(func) and _origin(func) == "xdsl"


def _defined_names(owner: type) -> list[str]:
    """Public names ``owner`` itself defines, in definition order."""
    try:
        annotations = list(inspect.get_annotations(owner))
    except Exception:  # Unresolvable annotations only hide annotation-only names.
        annotations = []
    names = dict.fromkeys([*annotations, *vars(owner)])
    # The keys of a ``TypedDict`` need not be identifiers, as in ``types.SideVisibility``, and
    # autodoc cannot document those.
    return [
        name
        for name in names
        if name.isidentifier()
        and not name.startswith("_")
        and not (_origin(owner) == PACKAGE and _injected_by_xdsl(vars(owner).get(name)))
    ]


def _documented_in_docstring(cls: type, config: Config) -> set[str]:
    """Attributes the class docstring's ``Attributes:`` section already documents."""
    lines = GoogleDocstring(inspect.getdoc(cls) or "", config, what="class").lines()
    return {m.group(1) for line in lines if (m := re.match(r"\.\. attribute:: (\S+)", line))}


def _directive_for(owner: type, name: str) -> str:
    value = vars(owner).get(name)
    if inspect.isfunction(value) or isinstance(value, classmethod | staticmethod):
        return "automethod"
    if isinstance(value, property | functools.cached_property):
        return "autoproperty"
    return "autoattribute"


def _member_groups(cls: type, config: Config) -> list[tuple[type, list[tuple[str, str]]]]:
    """Members to document, grouped by the class that defines them, nearest class first."""
    cut = first_xdsl_bases(cls)
    owners = [c for c in cls.__mro__ if _origin(c) == PACKAGE or c in cut]
    hidden = _documented_in_docstring(cls, config)

    groups: dict[type, list[tuple[str, str]]] = {owner: [] for owner in owners}
    resolved: set[str] = set()
    # Walk the whole MRO so a name resolves to the class Python would take it from, even when that
    # class is above the first xDSL level and the name is therefore not shown.
    for owner in cls.__mro__:
        for name in _defined_names(owner):
            if name in resolved:
                continue
            resolved.add(name)
            if owner in groups and name not in hidden:
                groups[owner].append((name, _directive_for(owner, name)))
    return [(owner, members) for owner, members in groups.items() if members]


class ApiClass(SphinxDirective):
    """Document a class, its own public members and those of its first-level xDSL bases."""

    required_arguments = 1

    def run(self) -> list[Node]:
        full_name = self.arguments[0]
        module_name, _, name = full_name.rpartition(".")
        cls = getattr(importlib.import_module(module_name), name)

        lines = [f".. autoclass:: {full_name}", "   :show-inheritance:", ""]
        for owner, members in _member_groups(cls, self.config):
            if owner is not cls:
                origin = f"{owner.__module__}.{owner.__qualname__}"
                lines += [f"   .. rubric:: Inherited from :py:class:`{origin}`", ""]
            for member, directive in members:
                lines += [f"   .. {directive}:: {full_name}.{member}", ""]
        return nested_parse_to_nodes(self.state, "\n".join(lines))


# -- Signatures ------------------------------------------------------------------------------------

# The longest signature, in characters as shown, that fits on one line of a class member.
SIGNATURE_LINE_LENGTH: Final[int] = 58


def _call_of(factory: object) -> str:
    name = getattr(factory, "__qualname__", "")
    return f"{name}()" if all(part.isidentifier() for part in name.split(".")) else "..."


def _show_default_factories(
    _app: Sphinx,
    what: str,
    _name: str,
    obj: object,
    _options: object,
    signature: str | None,
    return_annotation: str | None,
) -> tuple[str, str | None] | None:
    """Show a dataclass field's default factory as the call that makes the default, ``list()``.

    Python shows such a default as ``<factory>``, which is not valid Python. Sphinx cannot parse a
    signature that has one, and shows it as plain text, without links, colours or line breaks.
    """
    if what != "class" or not signature or not dataclasses.is_dataclass(obj):
        return None
    calls = iter(
        [
            _call_of(field.default_factory)
            for field in dataclasses.fields(obj)
            if field.init and field.default_factory is not dataclasses.MISSING
        ]
    )
    return re.sub("<factory>", lambda _: next(calls, "..."), signature), return_annotation


def _split_long_signatures(_app: Sphinx, doctree: document, _docname: str) -> None:
    """Put each parameter of a signature too long for one line on a line of its own.

    Sphinx's ``maximum_signature_line_length`` measures a signature as autodoc writes it, with
    every annotation fully qualified, so it also splits short signatures. Measure it as shown.
    """
    for signature in doctree.findall(addnodes.desc_signature):
        too_long = len(signature.astext()) > SIGNATURE_LINE_LENGTH
        for parameters in signature.findall(addnodes.desc_parameterlist):
            parameters["multi_line_parameter_list"] = too_long


# -- Page titles -----------------------------------------------------------------------------------

# The title of an API page: a dotted name, followed by the theme's link to the heading.
DOTTED_TITLE = re.compile(r"<h1>([\w.]+\.[\w.]+)(<a class=\"headerlink\")")


def _break_after_dots(
    _app: Sphinx, _pagename: str, _templatename: str, context: dict[str, Any], _doctree: object
) -> None:
    """Let a dotted page title wrap after its dots, rather than overflow or break mid-name."""
    if "body" in context:
        context["body"] = DOTTED_TITLE.sub(
            lambda m: f"<h1>{m[1].replace('.', '.<wbr>')}{m[2]}", context["body"], count=1
        )


def setup(app: Sphinx) -> dict[str, Any]:
    """Register the extension with Sphinx."""
    app.connect("config-inited", _add_inventory)
    app.connect("autodoc-process-signature", _show_default_factories)
    app.connect("doctree-resolved", _split_long_signatures)
    app.connect("html-page-context", _break_after_dots)
    app.add_directive("api-class", ApiClass)
    return {"parallel_read_safe": True, "parallel_write_safe": True}
