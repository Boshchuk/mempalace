"""Tests for ``mempalace.vcs.registry`` — RFC 003 entry-point discovery."""

from __future__ import annotations

from mempalace.vcs.git import GitVCSProvider
from mempalace.vcs.registry import load_providers


def test_load_providers_includes_git():
    """The built-in git provider must always be discoverable."""
    providers = load_providers()
    names = {p.name for p in providers}
    assert "git" in names, f"git provider not discovered; got {names}"


def test_git_entry_point_resolves_to_GitVCSProvider():
    """Sanity: the entry-point string in pyproject.toml resolves to the class."""
    providers = load_providers()
    git_providers = [p for p in providers if p.name == "git"]
    assert len(git_providers) == 1, "expected exactly one git provider"
    assert isinstance(git_providers[0], GitVCSProvider)
