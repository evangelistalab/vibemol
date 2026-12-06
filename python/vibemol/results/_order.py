"""Document positions and paths for the shared diagnostic report."""


def path_string(path):
    return "$" + "".join(f"[{part}]" if isinstance(part, int) else f".{part}" for part in path)


def text_key(value):
    # Compare strings by UTF-16 code unit, as the browser does.
    return value.encode("utf-16-be", errors="surrogatepass")


class DocumentOrder:
    """Sort in input order, with absent paths located at their nearest ancestor."""

    def __init__(self, document):
        self._positions = {}
        self._record(document, ())

    def _record(self, value, path):
        self._positions[path] = len(self._positions)
        members = value.items() if isinstance(value, dict) else enumerate(value) if isinstance(value, list) else ()
        for part, child in members:
            self._record(child, path + (part,))

    def position(self, path):
        while path not in self._positions:
            path = path[:-1]
        return self._positions[path]

    def key(self, path):
        return self.position(path), text_key(path_string(path))
