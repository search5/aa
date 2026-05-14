from flask import Flask
from .config import config_map
from .extensions import db, csrf


def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__, instance_relative_config=False)
    app.config.from_object(config_map[config_name])

    db.init_app(app)
    csrf.init_app(app)

    @app.get("/healthz")
    def health():
        return {"status": "ok"}

    return app
