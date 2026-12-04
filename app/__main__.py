"""Start the development server:  python -m app   (from the repository root)."""

from . import create_app

app = create_app()

if __name__ == "__main__":
    app.run(debug=True)
