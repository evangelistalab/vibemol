"""Optional stdio server for a VibeMol workspace."""

import sys
from importlib.util import find_spec

if sys.version_info < (3, 11) or not all(find_spec(name) for name in ("mcp", "playwright")):
    raise ImportError(
        "VibeMol MCP needs Python 3.11 or newer and the mcp extra. Install with "
        'python -m pip install "vibemol-widget[mcp] @ '
        'git+https://github.com/evangelistalab/vibemol@v0.11.0#subdirectory=python".'
    )
