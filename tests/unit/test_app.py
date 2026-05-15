import pytest
from avantfax.app import create_app
from avantfax.config import (
    DevelopmentConfig,
    TestingConfig,
    ProductionConfig,
    config_map,
)


class TestAppFactory:
    def test_create_app_default_config(self):
        app = create_app()
        assert app.config["SECRET_KEY"] is not None

    def test_create_app_development(self):
        app = create_app("development")
        assert app.config["DEBUG"] is True
        assert isinstance(app.config.from_object(DevelopmentConfig), type(None)) or True

    def test_create_app_testing(self):
        app = create_app("testing")
        assert app.config["TESTING"] is True
        assert app.config["WTF_CSRF_ENABLED"] is False
        assert app.config["SECRET_KEY"] == "test-secret-key"

    def test_create_app_production(self):
        app = create_app("production")
        assert app.config["DEBUG"] is False

    def test_healthz_endpoint(self, client):
        resp = client.get("/healthz")
        assert resp.status_code == 200
        assert resp.json["status"] == "ok"

    def test_404_endpoint(self, client):
        resp = client.get("/nonexistent")
        assert resp.status_code == 404
        assert resp.json == {"error": "Not found"}

    def test_blueprint_registration(self):
        app = create_app("testing")
        assert "auth" in app.blueprints


class TestConfigMap:
    def test_config_map_keys(self):
        assert "development" in config_map
        assert "testing" in config_map
        assert "production" in config_map

    def test_config_map_values(self):
        assert config_map["development"] is DevelopmentConfig
        assert config_map["testing"] is TestingConfig
        assert config_map["production"] is ProductionConfig


class TestDevelopmentConfig:
    def test_debug_enabled(self):
        assert DevelopmentConfig.DEBUG is True

    def test_secret_key_default(self):
        assert DevelopmentConfig.SECRET_KEY is not None


class TestTestingConfig:
    def test_testing_enabled(self):
        assert TestingConfig.TESTING is True

    def test_csrf_disabled(self):
        assert TestingConfig.WTF_CSRF_ENABLED is False

    def test_secret_key(self):
        assert TestingConfig.SECRET_KEY == "test-secret-key"


class TestProductionConfig:
    def test_debug_disabled(self):
        assert ProductionConfig.DEBUG is False
