# pyrefly: ignore [missing-import]
import pytest
from unittest.mock import AsyncMock, patch
from fastapi.testclient import TestClient
from fastapi import status

from app.main import app
from app.api.endpoints.auth import get_current_active_user

# Cliente de teste local
client = TestClient(app)

@pytest.fixture
def mock_run_bot_service():
    """Mocka a execução real do bot para evitar chamadas de rede no teste."""
    with patch("app.api.endpoints.bot.run_bot", new_callable=AsyncMock) as mock_run:
        mock_run.return_value = [{"nome": "streamer_teste", "views": "100", "contato": "contato@twitch.tv", "url": "https://twitch.tv"}]
        yield mock_run


def test_run_bot_restricted_game_forbidden(mock_run_bot_service):
    """Garante que o bot bloqueie a busca se o jogo não estiver na lista permitida do usuário."""
    # Configura override para usuário com categorias limitadas
    app.dependency_overrides[get_current_active_user] = lambda: {
        "email": "user@example.com",
        "is_active": True,
        "is_admin": False,
        "allowed_games": ["VALORANT", "Minecraft"]
    }

    try:
        response = client.post(
            "/api/run_bot",
            json={"min_views": 50, "max_views": 100, "game_name": "Counter-Strike"}
        )
        
        # Deve retornar 403 Forbidden
        assert response.status_code == status.HTTP_403_FORBIDDEN
        assert "Sua conta não tem autorização para realizar buscas na categoria" in response.json()["detail"]
        mock_run_bot_service.assert_not_called()
    finally:
        # Limpa o override
        app.dependency_overrides.clear()


def test_run_bot_allowed_game_success(mock_run_bot_service):
    """Garante que o bot execute se o jogo estiver explicitamente na lista permitida do usuário."""
    # Configura override
    app.dependency_overrides[get_current_active_user] = lambda: {
        "email": "user@example.com",
        "is_active": True,
        "is_admin": False,
        "allowed_games": ["VALORANT", "Minecraft"]
    }

    try:
        response = client.post(
            "/api/run_bot",
            json={"min_views": 50, "max_views": 100, "game_name": "Minecraft"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["success"] is True
        mock_run_bot_service.assert_called_once_with(min_views=50, max_views=100, game_name="Minecraft")
    finally:
        app.dependency_overrides.clear()


def test_run_bot_unrestricted_wildcard_success(mock_run_bot_service):
    """Garante que o bot permita buscar qualquer jogo se o usuário tiver wildcard '*' na lista."""
    # Configura override
    app.dependency_overrides[get_current_active_user] = lambda: {
        "email": "user@example.com",
        "is_active": True,
        "is_admin": False,
        "allowed_games": ["*"]
    }

    try:
        response = client.post(
            "/api/run_bot",
            json={"min_views": 50, "max_views": 100, "game_name": "Slots & Casino"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["success"] is True
        mock_run_bot_service.assert_called_once_with(min_views=50, max_views=100, game_name="Slots & Casino")
    finally:
        app.dependency_overrides.clear()


def test_run_bot_empty_unrestricted_success(mock_run_bot_service):
    """Garante que o bot permita buscar qualquer jogo se a lista de permitidos estiver vazia."""
    # Configura override
    app.dependency_overrides[get_current_active_user] = lambda: {
        "email": "user@example.com",
        "is_active": True,
        "is_admin": False,
        "allowed_games": []
    }

    try:
        response = client.post(
            "/api/run_bot",
            json={"min_views": 50, "max_views": 100, "game_name": "Fortnite"}
        )
        
        assert response.status_code == status.HTTP_200_OK
        assert response.json()["success"] is True
        mock_run_bot_service.assert_called_once_with(min_views=50, max_views=100, game_name="Fortnite")
    finally:
        app.dependency_overrides.clear()
