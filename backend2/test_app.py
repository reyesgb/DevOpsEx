from unittest.mock import MagicMock, patch

import pytest
import requests

import app as app_module


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def test_health_devuelve_ok(client):
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"status": "ok"}


def test_users_devuelve_datos_de_la_api(client):
    falsa = MagicMock()
    falsa.raise_for_status.return_value = None
    falsa.json.return_value = [{"id": 1, "name": "usuario de prueba"}]
    with patch("app.requests.get", return_value=falsa):
        respuesta = client.get("/users")
    assert respuesta.status_code == 200
    assert respuesta.get_json() == [{"id": 1, "name": "usuario de prueba"}]


def test_users_devuelve_500_si_la_api_falla(client):
    with patch("app.requests.get",
               side_effect=requests.exceptions.ConnectionError("sin red")):
        respuesta = client.get("/users")
    assert respuesta.status_code == 500
    assert "error" in respuesta.get_json()