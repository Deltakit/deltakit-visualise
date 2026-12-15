---
jupytext:
  text_representation:
    extension: .md
    format_name: myst
    format_version: 0.13
    jupytext_version: 1.19.6
kernelspec:
  display_name: deltakit (3.12.x)
  language: python
  name: python3
---

# deltakit-visualise

`deltakit-visualise` draws the quantum error correction programs you write with
[`deltakit-compile`](https://deltakit-docs.riverlane.com/projects/deltakit-compile/en/latest/index.html),
so that you can check what a program does before compiling it into a physical circuit. It shows a
Logical Assembly (LogASM) program as an interactive 3D diagram of its logical operations in
spacetime, and a logical patch as the plaquettes of its surface code.

```{figure} log_asm_visualiser/images/visualise_surface_code.png
:alt: A tall block of red and blue walls, beside a panel that draws the plaquettes of a distance 3 surface code patch

A quantum memory experiment in the spacetime view, with the surface code of its last round open
beside it.
```

With `deltakit-visualise`, you can:

- **See a program in spacetime**: every logical operation, from preparing and measuring a patch
  to lattice surgery between patches, is drawn in a 3D diagram whose vertical axis is time.
- **Look inside a patch**: draw the qubits and plaquettes of a logical patch, or step from the
  spacetime diagram into the surface code round by round.
- **Start from Python or from IR**: build a program with the Logical Assembly API, or read
  Logical Assembly IR from a `.mlir` file.
- **View the result where you work**: in a notebook cell, in your browser, or served over HTTP
  from a remote machine.
- **Shape the visualisation**: the views are built by compiler passes, and passes of your own can
  change what they show.

## Quick start

The program below is the one in the picture: it prepares a distance 3 patch, measures its
stabilisers for 20 rounds and measures it out. `visualise_space_time` draws it. In a notebook, the
view appears in the cell output, and anywhere else it opens in your browser.

```{code-cell} ipython3
:tags: [remove-output]

from deltakit_compile.frontend.logasm import (
    LogAsmBuilder,
    RotatedPlanarPatch,
)
from deltakit_visualise import LogicalAssemblyVisualiser

builder = LogAsmBuilder()
patch = builder.declare_patch(
    RotatedPlanarPatch(3, 3, location=(0, 0)),
)
patch.prepare("X")
patch.measure_stabilisers(20)
patch.measure("X")
program = builder.build_program()

visualiser = LogicalAssemblyVisualiser.from_log_asm_ir(program)
visualiser.visualise_space_time()
```

To open the surface code beside the diagram, as in the picture, call `visualise()` instead: see
[Stepping into the surface code from the spacetime view](log_asm_visualiser/logical_assembly_visualiser.md#stepping-into-the-surface-code-from-the-spacetime-view).

## Next steps

::::{grid} 1 1 2 2
:gutter: 3

:::{grid-item-card} Installation
:link: setup
:link-type: doc

Install `deltakit-visualise` from PyPI. No Node.js needed.
:::

:::{grid-item-card} Logical Assembly Visualiser
:link: log_asm_visualiser/logical_assembly_visualiser
:link-type: doc

Draw a program in spacetime, look inside a single patch, and serve the views over HTTP.
:::

:::{grid-item-card} Visualising logical operations
:link: log_asm_visualiser/operation_samples
:link-type: doc

A tour of how each logical operation is drawn, from declaring a patch to lattice surgery.
:::

:::{grid-item-card} API Reference
:link: api/index
:link-type: doc

Every public module, class and function of `deltakit_visualise`.
:::

::::

```{toctree}
:maxdepth: 1
:hidden:

setup
log_asm_visualiser/index
api/index
```
