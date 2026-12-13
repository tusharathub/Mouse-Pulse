"""Unit tests verifying Phase 9 packaging assets, icon generator, manifest, and spec."""

from __future__ import annotations

import importlib.util
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
PACKAGING_DIR = ROOT_DIR / "packaging"


def _load_build_ico():
    spec = importlib.util.spec_from_file_location(
        "mousepulse_generate_icon",
        PACKAGING_DIR / "generate_icon.py",
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_ico


def test_packaging_manifest_and_metadata_files_exist_and_are_valid() -> None:
    manifest_path = PACKAGING_DIR / "mousepulse.manifest"
    version_path = PACKAGING_DIR / "version_info.txt"
    spec_path = PACKAGING_DIR / "mousepulse.spec"
    installer_path = PACKAGING_DIR / "installer.iss"

    assert manifest_path.exists()
    assert version_path.exists()
    assert spec_path.exists()
    assert installer_path.exists()

    tree = ET.parse(manifest_path)
    xml_text = manifest_path.read_text(encoding="utf-8")
    assert tree.getroot().tag.endswith("assembly")
    assert "PerMonitorV2" in xml_text
    assert 'level="asInvoker"' in xml_text

    spec_text = spec_path.read_text(encoding="utf-8")
    assert 'name="MousePulse"' in spec_text
    assert "console=False" in spec_text

    iss_text = installer_path.read_text(encoding="utf-8")
    assert "MousePulse-Setup-" in iss_text
    assert "--minimized" in iss_text


def test_generate_ico_creates_valid_multi_resolution_ico(tmp_path: Path) -> None:
    build_ico = _load_build_ico()
    ico_path = tmp_path / "mousepulse.ico"
    result = build_ico(ico_path)
    assert result.exists()
    data = result.read_bytes()
    # Standard Windows ICO header: reserved=0, type=1, count=6
    assert data[:6] == b"\x00\x00\x01\x00\x06\x00"
    assert len(data) > 2000
