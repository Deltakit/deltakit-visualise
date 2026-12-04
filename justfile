# Show available recipes when `just` is run with no arguments.
default:
    @just --list

# Run the test suite.
test:
    uv run --group test pytest

# Run static-analysis checks.
lint:
    uv run --group lint typos
    uv run --group lint ruff check
    uv run --group lint ruff format --check
    uv run --group lint pydoclint .
    uv run --group lint mypy
    uv run --group lint deptry src

# Run security checks.
security:
    uv run --group security bandit .
    uv run --group security pip-audit --ignore-vuln CVE-2025-53000 --ignore-vuln PYSEC-2026-2132

# Download the JavaScript frontend into the source tree. Needs npm: see BUILD_GUIDE.md.
js:
    uv run dev_setup.py

# Build the HTML documentation, executing every notebook page.
# The pages render visualisations, which need the JavaScript frontend.
# `--fresh-env` re-reads every page so warnings from unchanged pages are not hidden.
docs: js
    uv run --group docs sphinx-build -W --fresh-env -b html docs docs/_build/html

# Build the source distribution and wheel.
build:
    uv build --no-sources

# Run the main local validation suite.
check: lint security test
