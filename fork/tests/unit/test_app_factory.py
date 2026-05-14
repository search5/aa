import pytest


def test_create_app_development():
    from avantfax.app import create_app
    a = create_app("development")
    assert a.config["DEBUG"] is True
    assert not a.config["TESTING"]


def test_create_app_testing():
    from avantfax.app import create_app
    a = create_app("testing")
    assert a.config["TESTING"] is True
    assert a.config["WTF_CSRF_ENABLED"] is False


def test_create_app_unknown_config_raises():
    from avantfax.app import create_app
    with pytest.raises(KeyError):
        create_app("nonexistent")


def test_health_endpoint(client):
    resp = client.get("/healthz")
    assert resp.status_code == 200
    assert resp.json["status"] == "ok"


def test_config_has_required_keys(app):
    assert "SECRET_KEY" in app.config
    assert "SQLALCHEMY_DATABASE_URI" in app.config
    assert "BCRYPT_WORK_FACTOR" in app.config
    assert "SESSION_LIFETIME_HOURS" in app.config


def test_development_config_debug_true():
    from avantfax.config import DevelopmentConfig
    assert DevelopmentConfig.DEBUG is True


def test_testing_config_csrf_disabled():
    from avantfax.config import TestingConfig
    assert TestingConfig.WTF_CSRF_ENABLED is False


def test_production_config_debug_false():
    from avantfax.config import ProductionConfig
    assert ProductionConfig.DEBUG is False


def test_config_map_has_all_envs():
    from avantfax.config import config_map
    assert "development" in config_map
    assert "testing" in config_map
    assert "production" in config_map
