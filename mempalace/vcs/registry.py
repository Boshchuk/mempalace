"""VCS provider registry — entry-point discovery (RFC 003 §2).

Third parties register providers via the ``mempalace.vcs`` entry-point group
in their package's ``pyproject.toml``::

    [project.entry-points."mempalace.vcs"]
    plastic = "mempalace_vcs_plastic:PlasticVCSProvider"

At runtime, ``load_providers()`` discovers everything registered under the
group (including the built-in ``git`` provider declared in mempalace's own
``pyproject.toml``) and returns instantiated provider objects.

If two packages register the same ``name``, the first discovered wins and a
warning is emitted; precedence is alphabetical by entry-point name.
"""

from __future__ import annotations

import logging
from importlib.metadata import entry_points

from .base import VCSProvider


_logger = logging.getLogger(__name__)

_ENTRY_POINT_GROUP = "mempalace.vcs"


def load_providers() -> list[VCSProvider]:
    """Discover and instantiate every registered VCS provider.

    Providers whose ``__init__`` raises (e.g. their CLI isn't installed) are
    skipped with a log warning rather than crashing the caller. ``scan()``
    sees an empty list rather than an exception.
    """
    eps = entry_points(group=_ENTRY_POINT_GROUP)
    seen: dict[str, VCSProvider] = {}
    for ep in sorted(eps, key=lambda e: e.name):
        try:
            provider_cls = ep.load()
        except Exception as exc:  # noqa: BLE001 — never crash on a bad provider
            _logger.warning("Failed to load VCS provider %r: %s", ep.name, exc)
            continue
        try:
            instance = provider_cls()
        except Exception as exc:  # noqa: BLE001
            _logger.warning("Failed to instantiate %r: %s", ep.name, exc)
            continue
        provider_name = getattr(instance, "name", ep.name)
        if provider_name in seen:
            _logger.warning(
                "VCS provider name conflict: %r already registered, ignoring %r",
                provider_name,
                ep.name,
            )
            continue
        seen[provider_name] = instance
    return list(seen.values())
