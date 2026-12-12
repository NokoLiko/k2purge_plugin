from ._version import __version__

try:  # only defined inside OrcaSlicer, where the `orca` module exists
    from .plugin import K2PurgePackage
except ImportError:
    pass
