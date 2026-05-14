from .app import create_app

__all__ = ["create_app"]


def main() -> None:  # pragma: no cover
    app = create_app()
    app.run()

