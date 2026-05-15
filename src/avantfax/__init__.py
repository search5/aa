def main() -> None:
    """Entry point for the AvantFAX application."""
    from avantfax.app import create_app
    app = create_app()
    app.run(debug=True)
