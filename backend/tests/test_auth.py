# pyrefly: ignore [missing-import]
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_password_hash

client = TestClient(app)

@pytest.fixture
def mock_sheets_services():
    """Fixture para mockar as funções de Sheets no auth."""
    with patch("app.api.endpoints.auth.get_user_by_email", new_callable=AsyncMock) as mock_get, \
         patch("app.api.endpoints.auth.create_user", new_callable=AsyncMock) as mock_create, \
         patch("app.api.endpoints.auth.get_all_users", new_callable=AsyncMock) as mock_all, \
         patch("app.api.endpoints.auth.update_user_status", new_callable=AsyncMock) as mock_update:
        yield mock_get, mock_create, mock_all, mock_update


def test_register_user_success(mock_sheets_services):
    mock_get, mock_create, _, _ = mock_sheets_services
    mock_get.return_value = None
    
    mock_create.return_value = {
        "email": "test@example.com",
        "is_active": False,
        "is_admin": False,
        "created_at": "2026-07-12T12:00:00"
    }

    response = client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "password": "securepassword"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert data["email"] == "test@example.com"
    assert data["is_active"] is False
    assert data["is_admin"] is False


def test_register_user_already_exists(mock_sheets_services):
    mock_get, _, _, _ = mock_sheets_services
    mock_get.return_value = {
        "email": "test@example.com",
        "hashed_password": "somehash",
        "is_active": False,
        "is_admin": False,
        "created_at": "2026-07-12T12:00:00"
    }

    response = client.post(
        "/api/auth/register",
        json={"email": "test@example.com", "password": "securepassword"}
    )
    
    assert response.status_code == 400
    assert response.json()["detail"] == "Já existe um usuário cadastrado com este e-mail."


def test_login_user_not_found(mock_sheets_services):
    mock_get, _, _, _ = mock_sheets_services
    mock_get.return_value = None

    response = client.post(
        "/api/auth/login",
        json={"email": "nonexistent@example.com", "password": "password123"}
    )
    
    assert response.status_code == 400
    assert response.json()["detail"] == "E-mail ou senha incorretos."


def test_login_user_incorrect_password(mock_sheets_services):
    mock_get, _, _, _ = mock_sheets_services
    mock_get.return_value = {
        "email": "test@example.com",
        "hashed_password": get_password_hash("correctpassword"),
        "is_active": True,
        "is_admin": False,
        "created_at": "2026-07-12T12:00:00"
    }

    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "wrongpassword"}
    )
    
    assert response.status_code == 400
    assert response.json()["detail"] == "E-mail ou senha incorretos."


def test_login_user_inactive_blocked(mock_sheets_services):
    mock_get, _, _, _ = mock_sheets_services
    mock_get.return_value = {
        "email": "test@example.com",
        "hashed_password": get_password_hash("password123"),
        "is_active": False,
        "is_admin": False,
        "created_at": "2026-07-12T12:00:00"
    }

    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "password123"}
    )
    
    assert response.status_code == 403
    assert response.json()["detail"] == "Sua conta ainda não foi aprovada pelo administrador."


def test_login_user_success_generates_jwt(mock_sheets_services):
    mock_get, _, _, _ = mock_sheets_services
    mock_get.return_value = {
        "email": "test@example.com",
        "hashed_password": get_password_hash("password123"),
        "is_active": True,
        "is_admin": False,
        "created_at": "2026-07-12T12:00:00"
    }

    response = client.post(
        "/api/auth/login",
        json={"email": "test@example.com", "password": "password123"}
    )
    
    assert response.status_code == 200
    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "bearer"
