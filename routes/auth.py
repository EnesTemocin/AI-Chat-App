from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import re
import xml.etree.ElementTree as ET
import os

from config import USER_FILE, USERNAME_REGEX
from services import validate_user, user_exists, add_user, load_users
from .helpers import login_required


auth_bp = Blueprint("auth", __name__, url_prefix="/auth")


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    error=None
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        if validate_user(username, password):
            session["username"] = username
            return redirect(url_for("main.index"))
        else:
            error = "Invalid username or password"
    return render_template("login.html", error=error)


@auth_bp.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()

        if not USERNAME_REGEX.match(username):
            return render_template("signup.html", error="Username must be 3-20 characters long and contain only letters, numbers, or underscores.")

        if user_exists(username):
            return render_template("signup.html", error="Username already taken!")

        add_user(username, password)
        session["username"] = username
        return redirect(url_for("main.index"))

    return render_template("signup.html", error=None)


@auth_bp.route("/logout")
@login_required
def logout():
    session.pop("username", None)  # remove username from session
    return redirect(url_for("auth.login"))
