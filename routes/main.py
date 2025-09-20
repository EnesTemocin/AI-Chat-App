from flask import Blueprint, render_template, session, redirect, url_for
import xml.etree.ElementTree as ET

from services.groups import get_group_last_messages
from .helpers import login_required
from services import load_messages, load_users, list_groups
from config import GROUPS_FILE
from services.messages import load_last_messages, load_group_messages

main_bp = Blueprint("main", __name__)

@main_bp.route("/", methods=["GET"])
def index():
    if "username" not in session:
        return redirect(url_for("auth.login"))
    
    messages = load_messages()
    all_users = load_users()
    current_user = session["username"]

    # Remove yourself from the list
    other_users = [u for u in all_users if u != current_user]
    groups = list_groups(current_user)


    # Load pending invitations for this user
    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()
    invites = []
    for group_elem in root.findall("group"):
        group_name = group_elem.find("name").text
        invitations_elem = group_elem.find("invitations")
        if invitations_elem is not None:
            for invite_elem in invitations_elem.findall("invite"):
                if invite_elem.text == current_user:
                    invites.append(group_name)

    # Get last messages for private chats
    user_last_messages = load_last_messages(current_user)

    # Get last messages for group chats
    group_last_messages = get_group_last_messages(groups)

    """
    other_users = sorted(
        other_users,
        key=lambda u: (user_last_messages.get(u) or {}).get("epoch", 0),
        reverse=True
    )

    groups = sorted(
        groups,
        key=lambda g: (group_last_messages.get(g["name"]) or {}).get("epoch", 0),
        reverse=True
    )

    """
    return render_template("index.html",
                           messages=messages,
                           username=current_user,
                           users=other_users,
                           groups=groups,
                           invites=invites,
                           user_last_messages=user_last_messages,
                           group_last_messages=group_last_messages)
