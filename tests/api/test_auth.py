"""US-05: log in, and get a token that carries role and company."""

from app.core.security import decode_token
from tests.conftest import NOW, PASSWORD

LOGIN = "/api/v1/auth/login"


def test_staff_login_returns_token_with_role_and_company(client, tenant):
    """QA-21: 200; token, role, company id."""
    for user in (tenant.manager, tenant.hr):
        response = client.post(LOGIN, json={"username": user.username, "password": PASSWORD})

        assert response.status_code == 200
        body = response.json()
        assert body["role"] == user.role
        assert body["company_id"] == tenant.company.id
        assert body["token_type"] == "bearer"
        assert body["expires_in"] == 12 * 60 * 60
        claims = decode_token(body["access_token"], NOW)
        assert (claims.user_id, claims.role, claims.company_id) == (
            user.id, user.role, tenant.company.id)


def test_login_with_wrong_password_returns_401(client, tenant):
    """QA-22: 401 AUTH_INVALID_CREDENTIALS; message does not say which part was wrong."""
    wrong_password = client.post(
        LOGIN, json={"username": tenant.manager.username, "password": "wrong"})
    unknown_user = client.post(LOGIN, json={"username": "nobody", "password": PASSWORD})

    for response in (wrong_password, unknown_user):
        assert response.status_code == 401
        assert response.json()["code"] == "AUTH_INVALID_CREDENTIALS"
        assert "access_token" not in response.json()
    # Both failures look the same, so the caller cannot tell which part was wrong.
    assert wrong_password.json() == unknown_user.json()


def test_driver_cannot_use_staff_login(client, tenant):
    """QA-58: a driver user on the staff login gets 401 AUTH_INVALID_CREDENTIALS."""
    response = client.post(
        LOGIN, json={"username": tenant.driver_user.username, "password": PASSWORD})

    assert response.status_code == 401
    assert response.json()["code"] == "AUTH_INVALID_CREDENTIALS"
