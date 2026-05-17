"""VCS providers for MemPalace (RFC 003).

Public surface:
    Person       — value object for (name, email) tuples
    VCSProvider  — ABC that providers implement

The first-party Git provider lives at ``mempalace/vcs/git.py``; third-party
providers register via the ``mempalace.vcs`` entry-point group declared in
``pyproject.toml``.

See ``docs/rfcs/003-vcs-provider-plugin-spec.md`` for the authoritative spec.
"""

from .base import Person, VCSProvider

__all__ = ["Person", "VCSProvider"]
