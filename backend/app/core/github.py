"""Helpers for validating and normalizing GitHub repository references."""

from __future__ import annotations

from urllib.parse import urlsplit


def normalize_github_repository(repository: str | None) -> str | None:
    """Return a GitHub repository as ``owner/name``.

    The UI historically accepted both ``owner/name`` and a full GitHub URL.
    Keeping the canonical value here prevents URLs from being embedded in the
    GitHub API path (which otherwise results in a misleading 404 response).
    """
    if repository is None:
        return None

    value = repository.strip()
    if not value:
        return None

    if value.startswith(("https://", "http://")):
        parsed = urlsplit(value)
        if parsed.netloc.lower() not in {"github.com", "www.github.com"}:
            raise ValueError("El repositorio debe pertenecer a github.com.")
        value = parsed.path.strip("/")

    if value.startswith("git@github.com:"):
        value = value.removeprefix("git@github.com:").strip("/")

    value = value.removesuffix(".git")

    parts = value.split("/")
    if len(parts) != 2 or not all(parts) or any(part in {".", ".."} for part in parts):
        raise ValueError("Formato de repositorio inválido. Usa owner/repo o una URL de GitHub.")

    return "/".join(parts)
