"""Git VCS provider for MemPalace (RFC 003 reference implementation).

Lifts the six private ``_git_*`` helpers that previously lived in
``project_scanner.py`` into a single ``GitVCSProvider`` class implementing
the ``VCSProvider`` ABC.

Behavior matches the prior implementation byte-for-byte: same subprocess
calls, same parsing, same return values — just dispatched through the
provider Protocol so non-git VCS providers can plug in alongside.
"""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import ClassVar, Optional

from .base import Person, VCSProvider


_GIT_TIMEOUT = 10
_MAX_COMMITS_PER_REPO = 1000


class GitVCSProvider(VCSProvider):
    """The first-party VCS provider — wraps the system ``git`` CLI.

    Per RFC 003: ``get_identity(repo=<path>)`` returns the per-workspace
    ``git config user.*`` values; ``get_identity(None)`` returns
    ``git config --global user.*``. Empty-string fields signal "unset" —
    callers (e.g. ``scan()``) may fall back from per-repo to global by
    calling both.
    """

    name: ClassVar[str] = "git"

    def find_repos(self, root: Path, max_depth: int = 6) -> list[Path]:
        # Delayed import so vcs/git.py can be loaded before project_scanner
        # finishes initializing (the registry instantiates providers before
        # scan() runs, but _walk is defined in project_scanner).
        from ..project_scanner import _walk

        root = root.resolve()
        repos: list[Path] = []
        if self._has_marker(root):
            repos.append(root)
        for dirpath, dirs, _ in _walk(root, max_depth):
            if dirpath == root:
                continue
            if self._has_marker(dirpath):
                repos.append(dirpath)
                dirs.clear()  # don't descend into nested repo contents from here
        return repos

    def get_identity(self, repo: Optional[Path] = None) -> Person:
        if repo is None:
            return self._global_identity()
        name = self._run(repo, "config", "user.name", timeout=2).strip()
        email = self._run(repo, "config", "user.email", timeout=2).strip()
        return Person(name=name, email=email)

    def get_authors(self, repo: Path, limit: int = _MAX_COMMITS_PER_REPO) -> list[Person]:
        out = self._run(
            repo,
            "log",
            f"--max-count={limit}",
            "--format=%aN|%aE",
        )
        result: list[Person] = []
        for line in out.splitlines():
            if "|" in line:
                name, email = line.split("|", 1)
                result.append(Person(name=name.strip(), email=email.strip()))
        return result

    # ---------------- private helpers (not part of the Protocol) ----------------

    @staticmethod
    def _has_marker(path: Path) -> bool:
        git_path = path / ".git"
        return git_path.is_dir() or git_path.is_file()

    @staticmethod
    def _run(cwd: Path, *args: str, timeout: int = _GIT_TIMEOUT) -> str:
        try:
            r = subprocess.run(
                ["git", "-C", str(cwd), *args],
                capture_output=True,
                text=True,
                timeout=timeout,
                check=False,
            )
            return r.stdout if r.returncode == 0 else ""
        except (OSError, subprocess.SubprocessError):
            return ""

    @staticmethod
    def _global_identity() -> Person:
        try:
            n = subprocess.run(
                ["git", "config", "--global", "user.name"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            ).stdout.strip()
            e = subprocess.run(
                ["git", "config", "--global", "user.email"],
                capture_output=True,
                text=True,
                timeout=2,
                check=False,
            ).stdout.strip()
            return Person(name=n, email=e)
        except (OSError, subprocess.SubprocessError):
            return Person(name="", email="")
