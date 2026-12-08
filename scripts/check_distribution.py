"""Offline distribution preflight; not a substitute for HACS/Hassfest CI."""
from pathlib import Path
import json
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "spalink_bestway"


def check_distribution(root: Path = ROOT, *, expected_version: str | None = None) -> None:
    """Check packaging, brand and translation invariants without network access."""
    base = root / "custom_components"
    assert sorted(p.name for p in base.iterdir() if p.is_dir() and not p.name.startswith((".", "__"))) == [DOMAIN], "Expected exactly one integration"
    integration = base / DOMAIN
    manifest = json.loads((integration / "manifest.json").read_text())
    hacs = json.loads((root / "hacs.json").read_text())
    assert manifest["domain"] == DOMAIN
    assert manifest["name"] and manifest["documentation"].startswith("https://")
    assert manifest["codeowners"] and manifest["config_flow"] is True
    assert re.fullmatch(r"\d+\.\d+\.\d+(?:-beta\.\d+)?", manifest["version"])
    if expected_version:
        assert manifest["version"] == expected_version.removeprefix("v"), "Tag/manifest version mismatch"
    assert hacs["name"] == manifest["name"]
    assert re.fullmatch(r"\d{4}\.\d{1,2}\.\d+", hacs["homeassistant"])
    for filename in ("LICENSE", "README.md", "README.fr.md", "CHANGELOG.md"):
        assert (root / filename).stat().st_size > 0
    for filename, size in (("icon.png", 256), ("icon@2x.png", 512)):
        data = (integration / "brand" / filename).read_bytes()
        assert data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR"
        assert struct.unpack("!II", data[16:24]) == (size, size)
    def paths(obj, prefix=()):
        for key, value in obj.items():
            if isinstance(value, dict):
                yield from paths(value, prefix + (key,))
            else:
                yield prefix + (key,)
    en = json.loads((integration / "translations/en.json").read_text())
    fr = json.loads((integration / "translations/fr.json").read_text())
    assert set(paths(en)) == set(paths(fr)), "EN/FR translation key mismatch"
    for filename in ("validate.yml", "release.yml"):
        workflow = (root / ".github/workflows" / filename).read_text()
        assert "hacs/action@" in workflow and "home-assistant/actions/hassfest@" in workflow
        assert not re.search(r"^\s*ignore\s*:", workflow, re.M), "HACS ignore is forbidden"
    print(f"Distribution preflight OK: {DOMAIN} {manifest['version']}, HA >= {hacs['homeassistant']}")


if __name__ == "__main__":
    check_distribution(expected_version=sys.argv[1] if len(sys.argv) > 1 else None)
