"""Restore the 499 original Sound Harbor assets from the public sample packs."""
import hashlib
import json
from pathlib import Path
import zipfile

root = Path(__file__).resolve().parent
expected = json.loads((root / "sample_manifest.json").read_text(encoding="utf-8"))
assert len(expected) == 499
library = root / "Library"
library.mkdir(exist_ok=True)
seen = set()
for pack in sorted((root / "SamplePacks").glob("samples-*.zip")):
    with zipfile.ZipFile(pack) as archive:
        for name in archive.namelist():
            if name not in expected or name in seen or Path(name).name != name:
                raise ValueError(f"Unexpected or repeated sample: {name}")
            data = archive.read(name)
            if hashlib.sha256(data).hexdigest() != expected[name]:
                raise ValueError(f"Sample verification failed: {name}")
            target = library / name
            temporary = target.with_suffix(".tmp")
            temporary.write_bytes(data)
            temporary.replace(target)
            seen.add(name)
if seen != set(expected):
    raise ValueError(f"Missing {len(expected) - len(seen)} original samples")
print(f"Verified and restored {len(seen)} original audio samples.")
