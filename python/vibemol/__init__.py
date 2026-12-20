"""VibeMol notebook integration."""

from importlib import import_module

__version__ = "0.11.0"
__all__ = ["CommandError", "CommandFuture", "PendingResult", "Viewer"]


def __getattr__(name):
    """Load the notebook integration on first access to a widget export."""
    if name not in __all__:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    value = getattr(import_module(".widget", __name__), name)
    globals()[name] = value
    return value
