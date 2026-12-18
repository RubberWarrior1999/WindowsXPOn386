"""Deterministic, offline RC5 component reconstruction. Python 3.11+."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_FILE = 32 * 1024 * 1024
MAX_TOTAL = 128 * 1024 * 1024

def digest(data):
    return hashlib.sha256(data).hexdigest()

def require(ok, message):
    if not ok:
        raise ValueError(message)

def name_ok(name):
    return isinstance(name, str) and name not in ("", ".", "..") and all(c.isalnum() or c in "._-" for c in name)

def load_catalog(root=ROOT, recipes=None):
    catalog = json.loads((root / "patches/rc5/catalog.json").read_text(encoding="utf-8"))
    require(catalog["format"] == "xp386-catalog-1", "Unknown catalog format")
    files = catalog["files"]
    require(len({x["name"].casefold() for x in files}) == len(files), "Duplicate output name")
    total = 0
    folder = (recipes if recipes is not None else root / "patches/rc5").resolve()
    result = []
    for row in files:
        require(name_ok(row["name"]), "Unsafe filename")
        for side in ("input", "output"):
            require(type(row[side]["bytes"]) is int and 0 <= row[side]["bytes"] <= MAX_FILE, "Invalid size")
        total += row["output"]["bytes"]
        require(Path(row["recipe"]).name == row["name"] + ".json", "Invalid recipe filename")
        path = folder / Path(row["recipe"]).name
        require(path.resolve().parent == folder, "Recipe outside selected directory")
        require(path.is_file(), "Missing private recipe: " + row["name"] + "; public repository alone is incomplete")
        raw = path.read_bytes()
        require(digest(raw) == row["recipe_sha256"], "Recipe checksum mismatch: " + row["name"])
        recipe = json.loads(raw)
        require(recipe["format"] == "xp386-byte-recipe-1", "Unknown recipe format")
        require(all(recipe[k] == row[k] for k in ("name", "input", "output")), "Catalog/recipe disagreement")
        result.append((row, recipe))
    require(total <= MAX_TOTAL, "Output set exceeds size limit")
    return result

def span(offset, count, size):
    require(type(offset) is int and type(count) is int and offset >= 0 and count > 0 and offset + count <= size, "Invalid copy range")

def reconstruct(source, recipe):
    require(len(source) == recipe["input"]["bytes"] and digest(source) == recipe["input"]["sha256"], "Wrong input: " + recipe["name"])
    out = bytearray()
    limit = recipe["output"]["bytes"]
    for op in recipe["operations"]:
        kind = op[0]
        if kind in ("source", "prior"):
            require(len(op) == 3, "Invalid copy operation")
            origin = source if kind == "source" else out
            span(op[1], op[2], len(origin))
            block = bytes(origin[op[1]:op[1] + op[2]])
        elif kind == "hex":
            require(len(op) == 2 and isinstance(op[1], str), "Invalid literal")
            block = bytes.fromhex(op[1])
            require(len(block) > 0, "Empty literal")
        elif kind == "fill":
            require(len(op) == 3 and type(op[1]) is int and 0 <= op[1] <= 255 and type(op[2]) is int and 0 < op[2] <= limit, "Invalid fill")
            block = bytes([op[1]]) * op[2]
        elif kind == "template":
            require(len(op) == 4, "Invalid template")
            span(op[1], op[2], len(out))
            block = bytearray(out[op[1]:op[1]+op[2]])
            last = 0
            for offset, literal in op[3]:
                edit = bytes.fromhex(literal)
                span(offset, len(edit), len(block))
                require(offset >= last, "Overlapping template edits")
                block[offset:offset+len(edit)] = edit
                last = offset + len(edit)
        else:
            raise ValueError("Unknown operation: " + str(kind))
        require(len(out) + len(block) <= limit, "Output overflow")
        out.extend(block)
    result = bytes(out)
    require(len(result) == limit and digest(result) == recipe["output"]["sha256"], "Output digest mismatch: " + recipe["name"])
    return result

def prepare(inputs, root=ROOT, recipes=None):
    built = {}
    reports = []
    for row, recipe in load_catalog(root, recipes):
        source = b"" if row["kind"] == "generated" else (inputs / row["name"]).read_bytes()
        require(len(source) == row["input"]["bytes"] and digest(source) == row["input"]["sha256"], "Wrong input: " + row["name"])
        if "alias" in recipe:
            require(recipe["alias"] in built, "Alias target must precede alias")
            output = built[recipe["alias"]]
            require(len(output) == row["output"]["bytes"] and digest(output) == row["output"]["sha256"], "Wrong alias digest")
        else:
            output = reconstruct(source, recipe)
        built[row["name"]] = output
        reports.append(dict(name=row["name"],bytes=len(output),sha256=digest(output)))
    return built, reports

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inputs", type=Path, required=True, help="Private flat folder of exact input files")
    parser.add_argument("--output", type=Path, required=True, help="New output folder; never overwritten")
    parser.add_argument("--recipes", type=Path, help="Private recipe folder; not distributed in the public repository")
    parser.add_argument("--plan", action="store_true", help="Reconstruct and verify in memory only")
    args = parser.parse_args()
    require(not args.output.exists(), "Output already exists; choose a new folder")
    built, reports = prepare(args.inputs.resolve(), recipes=args.recipes)
    receipt = dict(format="xp386-build-receipt-1",target="RC5 experimental",files=reports,checks="Exact component bytes; no new CPU, boot or PIT certification")
    if not args.plan:
        args.output.mkdir(parents=False, exist_ok=False)
        # A failed/interrupted build has no BUILD-VERIFIED.json receipt.
        for name, data in built.items():
            with (args.output / name).open("xb") as f:
                f.write(data)
        with (args.output / "BUILD-VERIFIED.json").open("x", encoding="utf-8") as f:
            json.dump(receipt, f, indent=2)
            f.write("\n")
    print(json.dumps(dict(mode="plan" if args.plan else "built",files=len(reports),output_bytes=sum(x["bytes"] for x in reports)),indent=2))

if __name__ == "__main__":
    main()

