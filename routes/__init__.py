from flask import Blueprint

# Import blueprints from route files
from .auth import auth_bp
from .chat import chat_bp
from .groups import groups_bp

# Make them available for app.py
__all__ = ["auth_bp", "chat_bp", "groups_bp"]
