#
# app.py
#
#    Flask app entry point. This is the only file that actually imports Flask;
#    everything else is plain Python and can be tested in isolation.
#
from flask import Flask
from api.routes import bp
from db.database import init_db


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(bp)
    init_db()
    return app


app = create_app()

if __name__ == "__main__":
    app.run(debug=True, port=5000)
