import os as _os
import logging
from dotenv import load_dotenv

from flask import Flask, jsonify, send_from_directory

from avantfax.config import config_map
from avantfax.extensions import db, csrf
from avantfax.config_validation import validate_config

logger = logging.getLogger(__name__)


def create_app(config_name: str | None = None) -> Flask:
    load_dotenv()

    if config_name is None:
        config_name = _os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    db.init_app(app)
    csrf.init_app(app)

    static_path = _os.path.join(_os.path.dirname(__file__), "static")
    if _os.path.isdir(static_path):
        @app.route("/static/<path:filename>")
        def static_files(filename):
            return send_from_directory(static_path, filename)

    with app.app_context():
        from avantfax.auth import routes as auth_routes
        from avantfax.inbox import routes as inbox_routes
        from avantfax.outbox import routes as outbox_routes
        from avantfax.archive import routes as archive_routes
        from avantfax.fax_view import routes as fax_view_routes
        from avantfax.sendfax import routes as sendfax_routes
        from avantfax.addressbook import routes as addressbook_routes
        from avantfax.admin import routes as admin_routes
        from avantfax.api import routes as api_routes
        from avantfax.settings import routes as settings_routes
        app.register_blueprint(auth_routes.bp)
        app.register_blueprint(inbox_routes.bp)
        app.register_blueprint(outbox_routes.bp)
        app.register_blueprint(archive_routes.bp)
        app.register_blueprint(fax_view_routes.bp)
        app.register_blueprint(sendfax_routes.bp)
        app.register_blueprint(addressbook_routes.bp)
        app.register_blueprint(admin_routes.bp)
        app.register_blueprint(api_routes.bp)
        app.register_blueprint(settings_routes.bp)

        @app.route("/")
        def index():
            from flask import redirect
            return redirect("/auth/login")

        @app.route("/healthz")
        def healthz():
            return jsonify({"status": "ok", "config": config_name})

        @app.errorhandler(404)
        def not_found(e):
            return jsonify({"error": "Not found"}), 404

        @app.errorhandler(500)
        def server_error(e):
            return jsonify({"error": "Internal server error"}), 500

    if config_name == "production":
        warnings = validate_config()
        for w in warnings:
            logger.warning("Config: %s", w)

    return app
