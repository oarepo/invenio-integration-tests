"""Generate oarepo/react-dependencies.json from the webpack bundles collected by invenio-testrig."""

import json
from pathlib import Path
from typing import Any

from pywebpack.helpers import merge_deps

THEME = "semantic-ui"
"""The theme of the oarepo webpack bundle (its ``default`` in oarepo/webpack.py)."""

UNTHEMED = "*"
"""invenio-testrig's theme name for unthemed bundles, these apply to every theme."""

SKIPPED_BUNDLES = {"oarepo"}
"""The oarepo bundle itself, it must not feed its previous (possibly stale) list back."""


def merge_webpack_dependencies(
    webpack_dependencies: dict[str, dict[str, Any]],
) -> tuple[dict[str, dict[str, dict[str, str]]], list[str]]:
    """Merge npm dependencies of all webpack bundles into the react-dependencies.json format.

    Merging is done by pywebpack, exactly as when building ``package.json``:
    the highest version range wins, different majors raise ``MergeConflictError``.

    :param webpack_dependencies: ``RuntimeState.webpack_dependencies`` of invenio-testrig
    :return: ``{THEME: {"dependencies": ..., "devDependencies": ..., "peerDependencies": ...}}``
        and a list of warnings (bundles that could not be loaded by testrig)
    """
    merged: dict[str, dict[str, str]] = {
        "dependencies": {},
        "devDependencies": {},
        "peerDependencies": {},
    }
    warnings = []
    for name in sorted(webpack_dependencies):
        info = webpack_dependencies[name]
        if name in SKIPPED_BUNDLES or info.get("distribution") in SKIPPED_BUNDLES:
            continue
        if "error" in info:
            warnings.append(f"webpack bundle {name} could not be loaded: {info['error']}")
            continue
        for theme in (UNTHEMED, THEME):
            if theme in info.get("themes", {}):
                merge_deps(merged, info["themes"][theme], incoming_label=name)

    return {THEME: {dep_type: dict(sorted(deps.items())) for dep_type, deps in merged.items()}}, warnings


def write_react_dependencies(path: Path, dependencies: dict) -> None:
    """Write react-dependencies.json in the format oarepo/webpack.py reads."""
    path.write_text(json.dumps(dependencies, indent=4, ensure_ascii=False) + "\n")
