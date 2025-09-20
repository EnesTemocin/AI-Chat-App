from flask import Blueprint, render_template, request, session, redirect, url_for
from flask_socketio import emit, join_room, leave_room
from datetime import datetime

from extensions import socketio
from services import save_message, load_messages, get_chat_file, load_users
from services.groups import get_group_last_messages, get_invitations, list_groups, save_group_message
from services.messages import load_last_messages
from .helpers import login_required
from config import online_users

import os

chat_bp = Blueprint("chat", __name__)


@chat_bp.route("/chat/<chat_with>")
@login_required
def private_chat(chat_with):
    if "username" not in session:
        return redirect(url_for("auth.login"))

    current_user = session["username"]

    # Prevent chatting with yourself
    if chat_with == current_user:
        return redirect(url_for("main.index"))

    messages = load_messages(current_user, chat_with)
    
    # Sidebar: users + groups + invitations
    all_users = load_users()
    other_users = [u for u in all_users if u != current_user]
    groups = list_groups(current_user)
    invites = get_invitations(current_user)
    
    user_last_messages = load_last_messages(current_user)
    group_last_messages = get_group_last_messages(groups)

    return render_template("index.html", 
                           messages=messages, 
                           username=current_user,
                           users=other_users,
                           groups=groups,
                           invites=invites,
                           chat_with=chat_with,
                           active_chat={"type": "private", "name": chat_with},
                           user_last_messages=user_last_messages,
                           group_last_messages=group_last_messages)


# ----------------------------
# Socket.IO Events
# ----------------------------

@socketio.on("send_message")
def handle_message(data):
    if "username" not in session:
        return

    sender = session["username"]
    text = data.get("text")
    chat_with = data.get("chat")
    chat_type = data.get("type")

    if not text:
        return

    # Save message
    if chat_type == "private":
        save_message(sender, text, chat_with)

        # Deliver to recipient if online
        if chat_with in online_users:
            emit("receive_message", {
                "sender": sender,
                "text": text,
                "chat": sender,
                "type": "private",
                "timestamp": datetime.now().strftime("%H:%M"),
                "sorting_time": datetime.now().timestamp()
            }, room=online_users[chat_with])

        # Echo back to sender so they also see their own message
        emit("receive_message", {
            "sender": sender,
            "text": text,
            "chat": chat_with,
            "type": "private",
            "timestamp": datetime.now().strftime("%H:%M"),
            "sorting_time": datetime.now().timestamp()
        }, room=request.sid)

    elif chat_type == "group":
        save_group_message(sender, text, chat_with)

        # Send only to group members
        emit("receive_message", {
            "sender": sender,
            "text": text,
            "chat": chat_with,
            "type": "group",
            "timestamp": datetime.now().strftime("%H:%M"),
            "sorting_time": datetime.now().timestamp()
        }, room=chat_with)
        

@socketio.on("connect")
def on_connect():
    if "username" in session:
        online_users[session["username"]] = request.sid
        print(f"{session['username']} connected")


@socketio.on("disconnect")
def on_disconnect():
    if "username" in session:
        online_users.pop(session["username"], None)
        print(f"{session['username']} disconnected")

""""
@socketio.on("private_message")
def handle_private_message(data):
    if "username" not in session:
        return
    sender = session["username"]
    recipient = data.get("recipient")
    message = data.get("message")

    # Save to private XML
    save_message(sender, message, recipient)

    # Send only to recipient if online
    if recipient in online_users:
        emit("receive_private_message",
            {"sender": sender,
            "text": message,
            "type": "private",
            "timestamp": datetime.now().strftime("%H:%M")},
            room=online_users[recipient])

    # Also echo back to sender so they see their own message
    emit("receive_private_message",
        {"sender": sender,
        "text": message,
        "type": "private",
        "timestamp": datetime.now().strftime("%H:%M")},
         room=request.sid)
"""
