"""Tests for generating oarepo/react-dependencies.json from collected webpack bundles."""

import json

import pytest
from pywebpack.errors import MergeConflictError

from invenio_integration_tests.react_dependencies import (
    merge_webpack_dependencies,
    write_react_dependencies,
)


def deps(**dependencies):
    return {"dependencies": dependencies, "devDependencies": {}, "peerDependencies": {}}


WEBPACK_DEPENDENCIES = {
    "invenio_app_rdm_theme": {
        "distribution": "invenio-app-rdm",
        "themes": {
            "semantic-ui": deps(hugerte="^1.0.11", react="^18.3.1"),
            "bootstrap3": deps(bootstrap="^3.4.1"),
        },
    },
    "invenio_rdm_records": {
        "distribution": "invenio-rdm-records",
        "themes": {"semantic-ui": deps(hugerte="^1.0.10", formik="^2.4.9")},
    },
    "unthemed": {"distribution": "x", "themes": {"*": deps(axios="^1.8.2")}},
    "oarepo": {
        "distribution": "oarepo",
        "themes": {"semantic-ui": deps(tinymce="^6.7.2")},
    },
    "broken": {"distribution": "y", "error": "ModuleNotFoundError: No module named 'z'"},
}


def test_merge_takes_semantic_ui_and_unthemed_without_oarepo():
    merged, warnings = merge_webpack_dependencies(WEBPACK_DEPENDENCIES)

    assert merged == {
        "semantic-ui": deps(
            axios="^1.8.2", formik="^2.4.9", hugerte="^1.0.11", react="^18.3.1"
        )
    }
    assert list(merged["semantic-ui"]["dependencies"]) == sorted(
        merged["semantic-ui"]["dependencies"]
    )
    assert warnings == [
        "webpack bundle broken could not be loaded: ModuleNotFoundError: No module named 'z'"
    ]


def test_merge_fails_on_major_conflict():
    with pytest.raises(MergeConflictError):
        merge_webpack_dependencies(
            {
                "a": {"distribution": "a", "themes": {"semantic-ui": deps(react="^16.0.0")}},
                "b": {"distribution": "b", "themes": {"semantic-ui": deps(react="^18.0.0")}},
            }
        )


def test_written_file_is_readable_as_theme_bundle_kwargs(tmp_path):
    merged, _ = merge_webpack_dependencies(WEBPACK_DEPENDENCIES)
    path = tmp_path / "react-dependencies.json"
    write_react_dependencies(path, merged)

    # oarepo/webpack.py passes this as WebpackThemeBundle(themes=...)
    assert json.loads(path.read_text()) == merged
