"""Official IJCAI-27 Author's Kit installer/verifier (`ijcai27.sty`, `named.bst`)."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Dict
import urllib.request
import zipfile

IJCAI27_ZIP_URL = "https://ijcai.org/sites/default/files/Guidelines/FormattingGuidelines-IJCAI-27.zip"
REQUIRED_FILES = ("ijcai27.sty", "named.bst")


def ensure_ijcai27_kit(target_dir: Path, *, allow_download: bool = True) -> Dict[str, bool]:
    """Ensure `ijcai27.sty` and `named.bst` exist inside `target_dir` without modifying upstream notices."""
    target_dir.mkdir(parents=True, exist_ok=True)
    missing = [name for name in REQUIRED_FILES if not (target_dir / name).is_file()]
    if missing and allow_download:
        req = urllib.request.Request(IJCAI27_ZIP_URL, headers={"User-Agent": "TheSebeniChronicle/3.1"})
        with urllib.request.urlopen(req, timeout=30) as resp:
            archive_bytes = resp.read()
        with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
            for member in zf.namelist():
                base = Path(member).name
                if base in REQUIRED_FILES:
                    (target_dir / base).write_bytes(zf.read(member))
    return {name: (target_dir / name).is_file() for name in REQUIRED_FILES}
