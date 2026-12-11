from unittest.mock import MagicMock, patch

import pytest
import requests

import app as app_module


@pytest.fixture
def client():
    app_module.app.config["TESTING"] = True
    return app_module.app.test_client()


def _respuesta_falsa(datos):
    falsa = MagicMock()
    falsa.raise_for_status.return_value = None
    falsa.json.return_value = datos
    return falsa


def test_health_devuelve_ok(client):
    respuesta = client.get("/health")
    assert respuesta.status_code == 200
    assert respuesta.get_json() == {"status": "ok"}


def test_pagina_principal_carga(client):
    respuesta = client.get("/")
    assert respuesta.status_code == 200
    assert b"Microservices Data Viewer" in respuesta.data


def test_show_posts_muestra_datos_del_backend1(client):
    with patch("app.requests.get",
               return_value=_respuesta_falsa([{"id": 1, "title": "post de prueba"}])):
        respuesta = client.post("/show_posts")
    assert respuesta.status_code == 200
    assert b"post de prueba" in respuesta.data


def test_show_users_muestra_datos_del_backend2(client):
    with patch("app.requests.get",
               return_value=_respuesta_falsa([{"id": 1, "name": "usuario de prueba"}])):
        respuesta = client.post("/show_users")
    assert respuesta.status_code == 200
    assert b"usuario de prueba" in respuesta.data


def test_show_posts_informa_error_si_backend_cae(client):
    with patch("app.requests.get",
               side_effect=requests.exceptions.ConnectionError("sin red")):
        respuesta = client.post("/show_posts")
    assert respuesta.status_code == 200
    assert b"Failed to fetch posts" in respuesta.data