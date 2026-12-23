from __future__ import annotations

from ingest_merge.domain import ports


def test_the_ports_module_exports_the_three_storage_interfaces() -> None:
    assert ports.__all__ == ["IngestStore", "MemberReader", "UnitOfWork"]
    assert all(hasattr(ports, name) for name in ports.__all__)
