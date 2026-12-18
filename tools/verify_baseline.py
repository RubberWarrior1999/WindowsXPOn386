"""Verify the selected reference's private components; no patching or VM access."""
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_baseline(root=ROOT):
    root = Path(root).resolve()
    selection = json.loads((root / "project-baseline.json").read_text(encoding="utf-8"))
    if selection.get("format") != "xp386-project-baseline-v1":
        raise ValueError("Unknown baseline selection format")
    path = (root / selection["catalog"]).resolve()
    if not path.is_relative_to(root):
        raise ValueError("The catalog must remain inside the repository")
    catalog = json.loads(path.read_text(encoding="utf-8"))
    if catalog.get("baseline") != selection.get("active_baseline"):
        raise ValueError("Selection and reference catalog disagree")
    return catalog


def validate_catalog(catalog):
    if catalog.get("format") != "xp386-reference-components-v1":
        raise ValueError("Unknown reference catalog format")
    if catalog.get("baseline") != "v15-classic":
        raise ValueError("This verifier expects the selected reference kernel profile")
    rows = catalog.get("files", [])
    if not 1 <= len(rows) <= 64:
        raise ValueError("A bounded component list is required")
    seen = set()
    for row in rows:
        name = row["name"]
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name) or name in (".", ".."):
            raise ValueError("Expected a single component filename")
        if name.casefold() in seen:
            raise ValueError("Duplicate component name")
        seen.add(name.casefold())
        identity = row["output"]
        if type(identity["bytes"]) is not int or identity["bytes"] <= 0:
            raise ValueError("Invalid component size")
        if not re.fullmatch(r"[0-9a-f]{64}", identity["sha256"]):
            raise ValueError("Invalid SHA-256")
    return rows


def verify_components(catalog, open_component):
    """The caller supplies read-only streams; all catalog entries must match."""
    records = []
    for row in validate_catalog(catalog):
        digest = hashlib.sha256()
        size = 0
        with open_component(row["name"]) as stream:
            while chunk := stream.read(1024 * 1024):
                size += len(chunk)
                if size > row["output"]["bytes"]:
                    raise ValueError("Component size mismatch: " + row["name"])
                digest.update(chunk)
        if size != row["output"]["bytes"] or digest.hexdigest() != row["output"]["sha256"]:
            raise ValueError("Component identity mismatch: " + row["name"])
        records.append({"name": row["name"], "identity": True})
    return {
        "status": "REFERENCE_COMPONENTS_MATCH",
        "baseline": catalog["baseline"],
        "components": records,
        "scope": "Only the declared reference component subset",
        "runtime_certified": False,
        "public_reconstruction_complete": False,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path, help="Private directory of expanded reference components")
    args = parser.parse_args()
    directory = args.directory.resolve()
    if not directory.is_dir():
        parser.error("Select an existing private component directory")

    def open_component(name):
        path = (directory / name).resolve()
        if not path.is_relative_to(directory):
            raise ValueError("Component resolves outside the supplied directory")
        return path.open("rb")

    try:
        print(json.dumps(verify_components(load_baseline(), open_component), indent=2))
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, str(error) + "\n")


if __name__ == "__main__":
    main()
