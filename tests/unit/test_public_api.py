from __future__ import annotations

import ingest_merge


def test_package_root_exports_only_the_version() -> None:
    assert ingest_merge.__all__ == ["__version__"]
    assert ingest_merge.__version__ == "0.1.0"
