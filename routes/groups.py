import os
from flask import Blueprint, render_template, request, session, redirect, url_for, flash
from flask_socketio import emit, join_room, leave_room
from datetime import datetime

from config import GROUPS_FILE
from extensions import socketio
from services import (
    save_group_message, load_group_messages, add_group_to_xml,
    list_groups, add_invitation, get_group_file
)
from services.groups import get_group_last_messages, get_invitations
from services.messages import load_last_messages
from .helpers import login_required
import xml.etree.ElementTree as ET
from services import load_users
from services.utils import indent


groups_bp = Blueprint("groups", __name__)


@groups_bp.route("/group/<group_name>")
def group_chat(group_name):
    if "username" not in session:
        return redirect(url_for("auth.login"))
    else:
        current_user = session["username"]

    messages = load_group_messages(group_name)
    
    all_users = load_users()
    other_users = [u for u in all_users if u != current_user]
    groups = list_groups(current_user)
    invites = get_invitations(current_user)
    
    # Load last messages
    user_last_messages = load_last_messages(current_user)
    group_last_messages = get_group_last_messages(groups)
    
    return render_template("index.html",
                           messages=messages,
                           username=current_user,
                           users=other_users,
                           groups=groups,
                           invites=invites,
                           chat_with=group_name,
                           active_chat={"type": "group", "name": group_name},
                           user_last_messages=user_last_messages,
                           group_last_messages=group_last_messages,)


@groups_bp.route("/create_group", methods=["GET", "POST"])
def create_group():
    if "username" not in session:
        return redirect(url_for("auth.login"))
    
    current_user = session["username"]
    all_users = load_users()
    other_users = [u for u in all_users if u != current_user]

    if request.method == "POST":
        group_name = request.form["group_name"].strip()
        creator = current_user
        members = request.form.getlist("members")
        members.append(creator)

        if not group_name:
            return render_template("create_group.html", error="Group name cannot be empty.", users=other_users)
        
        if not add_group_to_xml(group_name, creator, members):
            return render_template("create_group.html", error="Group already exists.", users=other_users)

        # Create XML for group if not exists
        group_file = get_group_file(group_name)
        if not os.path.exists(group_file):
            root = ET.Element("conversations")
            tree = ET.ElementTree(root)
            tree.write(group_file)

        return redirect(url_for("groups.group_chat", group_name=group_name))

    return render_template("create_group.html", error=None, users=other_users)


@groups_bp.route("/group/<group_name>/invite", methods=["GET", "POST"])
def invite_to_group(group_name):
    if "username" not in session:
        return redirect(url_for("auth.login"))

    users = load_users()
    current_user = session["username"]
    other_users = [u for u in users if u != current_user]

    if request.method == "POST":
        invited_user = request.form["username"]
        if add_invitation(group_name, invited_user):  # <-- call helper
            return f"Invitation sent to {invited_user}."
        else:
            return f"{invited_user} is already a member or already invited."

    return render_template("invite.html",
                           group_name=group_name,
                           users=other_users)


@groups_bp.route("/invitations")
def view_invitations():
    if "username" not in session:
        return redirect(url_for("auth.login"))

    username = session["username"]
    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()
    invites = []

    for group_elem in root.findall("group"):
        group_name = group_elem.find("name").text
        invitations_elem = group_elem.find("invitations")
        if invitations_elem is not None:
            for invite_elem in invitations_elem.findall("invite"):
                if invite_elem.text == username:
                    invites.append(group_name)

    return render_template("invitations.html", invites=invites)


@groups_bp.route("/group/<group_name>/accept")
def accept_invitation(group_name):
    if "username" not in session:
        return redirect(url_for("auth.login"))
    username = session["username"]

    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()

    for group_elem in root.findall("group"):
        if group_elem.find("name").text == group_name:
            invitations_elem = group_elem.find("invitations")
            if invitations_elem is not None:
                for invite_elem in invitations_elem.findall("invite"):
                    if invite_elem.text == username:
                        invitations_elem.remove(invite_elem)
                        members_elem = group_elem.find("members")
                        ET.SubElement(members_elem, "member").text = username

                        indent(root)
                        tree.write(GROUPS_FILE, encoding="utf-8", xml_declaration=True)
                        return redirect(url_for("main.index"))

    return f"No invitation found for {group_name}"


# ----------------------------
# Socket.IO Events
# ----------------------------
"""
@socketio.on("group_message")
def handle_group_message(data):
    if "username" not in session:
        return
    sender = session["username"]
    group_name = data["group_name"]
    message = data["message"]

    # Save to XML
    save_group_message(sender, message, group_name)

    # Broadcast to all in group
    emit("receive_message",
     {"sender": sender,
      "text": message,
      "chat": group_name,
      "type": "group",
      "timestamp": datetime.now().strftime("%H:%M")},
     room=group_name)
    
"""

@socketio.on("join_group")
def handle_join_group(data):
    if "username" not in session:
        return
    group_name = data["group_name"]
    join_room(group_name)
    print(f"{session['username']} joined group {group_name}")


@socketio.on("leave_group")
def handle_leave_group(data):
    if "username" not in session:
        return
    group_name = data["group_name"]
    leave_room(group_name)
    print(f"{session['username']} left group {group_name}")
