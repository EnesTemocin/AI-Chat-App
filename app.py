from flask import Flask, render_template
from extensions import socketio
from routes import auth_bp, chat_bp, groups_bp
from routes.main import main_bp
from routes.ai import ai_bp
from datetime import datetime


def create_app():
    app = Flask(__name__)
    app.config.from_object("config.Config")

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(groups_bp)
    app.register_blueprint(main_bp)
    app.register_blueprint(ai_bp)

    return app


if __name__ == "__main__":
    app = create_app()
    socketio.init_app(app)
    socketio.run(app, debug=True)
