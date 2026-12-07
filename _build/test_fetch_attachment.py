#!/usr/bin/env python3
"""Checks which addresses _build/fetch_attachment.py accepts. No network.

    python3 _build/test_fetch_attachment.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fetch_attachment as F  # noqa: E402

OK = ["https://github.com/user-attachments/files/18234567/Mesh_Rationale.md",
      "https://github.com/styg-DRep/coordination-commons/files/123/x.md"]
BAD = ["https://evil.example/x.md", "https://github.com/other/repo/files/1/x.md",
       "https://github.com.evil.io/user-attachments/files/1/x", "http://github.com/user-attachments/files/1/x.md",
       "https://github.com/user-attachments/files/1/x.md?u=https://evil",
       "https://raw.githubusercontent.com/a/b/main/x.md"]

assert all(F.allowed(u) for u in OK), [u for u in OK if not F.allowed(u)]
assert not any(F.allowed(u) for u in BAD), [u for u in BAD if F.allowed(u)]
assert F.STORAGE.match("https://objects.githubusercontent.com/x")
assert not F.STORAGE.match("https://githubusercontent.com.evil.io/x")
print("attachment addresses: OK")
