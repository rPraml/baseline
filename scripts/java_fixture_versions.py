"""Read fixture-owned versions and reject stale Boot archives during compatibility probes."""
from pathlib import Path
import xml.etree.ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
NS = {"m": "http://maven.apache.org/POM/4.0.0"}


def property_value(pom: Path, name: str) -> str:
    value = ET.parse(pom).findtext(f"./m:properties/m:{name}", namespaces=NS)
    if not value or value.strip() != value or "${" in value:
        raise ValueError(f"Missing/nonliteral fixture property {name} in {pom}")
    return value


def boot_version() -> str:
    return property_value(ROOT / "fixtures/spring-boot-positive/pom.xml", "spring-boot.version")


def pit_version() -> str:
    return property_value(ROOT / "baseline-parent/pom.xml", "pitest.version")


def require_current_boot_archive(path: Path) -> None:
    expected = f"BOOT-INF/lib/spring-boot-{boot_version()}.jar"
    with ZipFile(path) as archive:
        if expected not in archive.namelist():
            raise ValueError(f"Stale/mismatched Boot artifact {path}: expected {expected}; rebuild the fixture")
