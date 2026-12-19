from importlib.metadata import PackageNotFoundError, version as _version
try:
    __version__ = _version('kokkoro')  # this package ships as part of Kokkoro, and takes its version
except PackageNotFoundError:  # a checkout that is not installed
    __version__ = 'unknown'
