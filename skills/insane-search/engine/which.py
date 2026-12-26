"""PATH lookup that never picks a program out of the folder we were started in.

`shutil.which` follows relative PATH entries such as `./node_modules/.bin`, and on Windows it also looks in the
current folder first (always before Python 3.12). Either way a `node` or `npm.cmd` inside the user's project
would run instead of the installed one.
"""
from __future__ import annotations

import os
from typing import Optional


def which(name: str) -> Optional[str]:
    """Absolute path of `name`, or None. Only absolute PATH folders count, because callers start it from another folder."""
    nt = os.name == "nt"
    exts = [e for e in os.environ.get("PATHEXT", ".COM;.EXE;.BAT;.CMD").split(";") if e] if nt else [""]
    for folder in os.environ.get("PATH", os.defpath).split(os.pathsep):
        folder = folder.strip('"') if nt else folder
        if not os.path.isabs(folder):
            continue
        for ext in exts:
            path = os.path.join(folder, name + ext)
            if os.path.isfile(path) and os.access(path, os.X_OK):
                return path
    return None
