"""VCS provider plugin contract for MemPalace (RFC 003).

A provider answers three questions about a workspace tree:

- ``find_repos`` — where are the workspace roots under a given path
- ``get_identity`` — who is the active user (per-workspace or global)
- ``get_authors`` — who has committed to a workspace (one Person per attribution)

The first-party Git provider lives at ``mempalace/vcs/git.py``; third-party
providers ship as separate packages and register via the ``mempalace.vcs``
entry-point group (see RFC 003 §2).

A provider method MUST NOT raise on absence of its VCS — an empty
``find_repos`` result handles that. On environmental misconfiguration
(CLI not installed, server unreachable), raising any ``Exception`` is
acceptable — core catches it in ``project_scanner.scan`` and logs the
provider as skipped, so a missing ``cm`` CLI doesn't break a git-only
user's scan.

See ``docs/rfcs/003-vcs-provider-plugin-spec.md`` for the authoritative spec.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import ClassVar, Optional


@dataclass(frozen=True)
class Person:
    """A ``(name, email)`` pair from a VCS layer.

    Used both for the active user identity and for individual commit
    attributions. Where a VCS stores only an email (Plastic SCM, some
    Perforce modes), ``name`` is derived (typically from the email prefix)
    or set equal to ``email``. Both fields are non-None strings; empty
    string signals "unknown" rather than ``None``.
    """

    name: str
    email: str


class VCSProvider(ABC):
    """Read-side surface for one version control system."""

    name: ClassVar[str]
    """Stable identifier — ``"git"``, ``"plastic"``, ``"p4"``, ``"svn"``, etc."""

    @abstractmethod
    def find_repos(self, root: Path, max_depth: int = 6) -> list[Path]:
        """Return workspace roots of this VCS type under ``root``.

        For git: directories containing ``.git``. For Plastic: directories
        containing ``.plastic``. For VCS systems without nesting (Plastic),
        this typically returns ``[root]`` if root is itself a workspace,
        else ``[]``.
        """

    @abstractmethod
    def get_identity(self, repo: Optional[Path] = None) -> Person:
        """Current user identity. ``repo=None`` means cross-workspace.

        For git, ``repo=<path>`` runs ``git config user.*`` in that
        workspace (falling back to global if unset); ``repo=None`` runs
        ``git config --global``. For Plastic, both forms return
        ``cm whoami`` (no per-workspace identity).

        On failure (stale auth, command-not-found, etc.) MUST return
        ``Person("", "")`` rather than raising.
        """

    @abstractmethod
    def get_authors(self, repo: Path, limit: int = 1000) -> list[Person]:
        """Commit-attribution Persons from the workspace's history.

        One entry per attribution — a contributor with 50 commits appears
        50 times. Core's ``_dedupe_people`` collapses to per-author counts.
        Bots are filtered by core's ``_is_bot``, not the provider.

        ``limit`` caps history depth. Providers SHOULD respect it for
        parity with the git reference implementation but MAY return more
        if their VCS surfaces history cheaply.
        """
