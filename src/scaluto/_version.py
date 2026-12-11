"""Single source of truth for the package version.

``pyproject.toml`` reads this file (via ``[tool.hatch.version]``) rather than
the other way around, so this is the one place to bump on release.
"""

__version__ = "0.1.0"
