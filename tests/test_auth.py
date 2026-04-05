def test_register_success(client):
    response = client.post(
        "/register",
        json={
            "email": "new-user@example.com",
            "password": "secret123",
        },
    )

    assert response.status_code == 201
    data = response.json()["user"]
    assert data["email"] == "new-user@example.com"
    assert data["role"] == "user"


def test_login_success(client):
    client.post(
        "/register",
        json={
            "email": "login-user@example.com",
            "password": "secret123",
        },
    )

    response = client.post(
        "/login",
        json={
            "email": "login-user@example.com",
            "password": "secret123",
        },
    )

    assert response.status_code == 200
    assert response.json()["token"]


def test_login_wrong_password(client):
    client.post(
        "/register",
        json={
            "email": "wrong-password@example.com",
            "password": "secret123",
        },
    )

    response = client.post(
        "/login",
        json={
            "email": "wrong-password@example.com",
            "password": "bad-password",
        },
    )

    assert response.status_code == 401
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
