#!/usr/bin/env python3
"""Start the engine from any folder.

`python3 -m engine` searches the current folder first, so a project's own `engine/` folder or a
stray `json.py` would run instead of ours. Started by path, Python searches this folder instead.

    python3 <this folder>/run.py "<URL>" [options]                 the engine
    python3 <this folder>/run.py x_search "<keyword>" [options]    keyword search on X
"""
import sys

if __name__ == "__main__":
    if sys.argv[1:2] == ["x_search"]:
        del sys.argv[1]
        from engine.x_search import main
    else:
        from engine.__main__ import main
    sys.exit(main())
