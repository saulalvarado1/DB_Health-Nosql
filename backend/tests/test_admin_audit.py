from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.api.dependencies import get_current_admin


def test_admin_dependency_allows_administrator() -> None:
    user = SimpleNamespace(is_admin=True)

    assert get_current_admin(user) is user


def test_admin_dependency_rejects_regular_user() -> None:
    with pytest.raises(HTTPException) as error:
        get_current_admin(SimpleNamespace(is_admin=False))

    assert error.value.status_code == 403
    assert error.value.detail == "Se requiere una cuenta administradora."
