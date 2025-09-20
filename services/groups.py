import os
import xml.etree.ElementTree as ET
from datetime import datetime
from config import GROUPS_FILE
from .utils import indent
import re
import html



def safe_filename(name: str) -> str:
    """Sanitize group name to a safe filename (no quotes, slashes, etc.)"""
    name = html.unescape(name)
    # Replace anything not alphanumeric, dash, underscore, or space
    safe = re.sub(r"[^a-zA-Z0-9_\- ]", "", name)
    return safe.strip().replace(" ", "_") + ".xml"


def get_group_file(group_name):
    """Return XML file path for a group chat"""
    os.makedirs("group_chats", exist_ok=True)
    return os.path.join("group_chats", safe_filename(group_name))


def save_group_message(sender, message, group_name):
    filename = get_group_file(group_name)

    if not os.path.exists(filename):
        root = ET.Element("conversations")
        tree = ET.ElementTree(root)
        tree.write(filename)

    tree = ET.parse(filename)
    root = tree.getroot()

    msg_elem = ET.SubElement(root, "message")
    ET.SubElement(msg_elem, "sender").text = sender
    ET.SubElement(msg_elem, "timestamp").text = datetime.now().isoformat()
    ET.SubElement(msg_elem, "text").text = message

    indent(root)
    tree.write(filename, encoding="utf-8", xml_declaration=True)


def load_group_messages(group_name):
    filename = get_group_file(group_name)
    if not os.path.exists(filename):
        return []

    tree = ET.parse(filename)
    root = tree.getroot()
    messages = []
    for msg in root.findall("message"):
        sender = msg.find("sender").text
        ts_iso = msg.find("timestamp").text or ""
        text = msg.find("text").text or ""
        try:
            dt = datetime.fromisoformat(ts_iso)
            time_pretty = dt.strftime("%H:%M")
            epoch = int(dt.timestamp() * 1000)
        except:
            time_pretty = ts_iso
            epoch = 0
        messages.append(
            {"sender": sender, "timestamp": time_pretty, "epoch": epoch, "text": text, "sorting_time": datetime.now().timestamp()}, 
            )
    return messages


def get_group_last_messages(groups):
    last_messages = {}
    for group in groups:
        messages = load_group_messages(group["name"])
        if messages:
            last_messages[group["name"]] = messages[-1]
        else:
            last_messages[group["name"]] = None
    return last_messages



def add_group_to_xml(group_name, creator, members=None):
    """Add a new group to groups.xml"""
    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()

    # Prevent duplicates
    for g in root.findall("group"):
        if g.find("name").text == group_name:
            return False

    group_elem = ET.SubElement(root, "group")
    ET.SubElement(group_elem, "name").text = group_name
    ET.SubElement(group_elem, "creator").text = creator

    members_elem = ET.SubElement(group_elem, "members")
    if members:
        for m in set(members):
            ET.SubElement(members_elem, "member").text = m
    else:
        ET.SubElement(members_elem, "member").text = creator

    indent(root)
    tree.write(GROUPS_FILE, encoding="utf-8", xml_declaration=True)
    return True


def list_groups(username):
    if not os.path.exists(GROUPS_FILE):
        return []

    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()
    groups = []

    for group_elem in root.findall("group"):
        name_elem = group_elem.find("name")
        creator_elem = group_elem.find("creator")

        name = name_elem.text if name_elem is not None else None
        creator = creator_elem.text if creator_elem is not None else None

        members_elem = group_elem.find("members")
        members = [m.text for m in members_elem.findall("member")] if members_elem is not None else []

        # only include groups where the user is a member
        if username in members and name:
            groups.append({
                "name": name,
                "creator": creator
            })

    return groups


def add_invitation(group_name, invited_user):
    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()

    for group_elem in root.findall("group"):
        name_elem = group_elem.find("name")
        if name_elem is not None and name_elem.text == group_name:
            # Check if already a member
            members_elem = group_elem.find("members")
            if members_elem is not None:
                members = [m.text for m in members_elem.findall("member")]
                if invited_user in members:
                    return False  # already member

            # Add to invitations
            invitations_elem = group_elem.find("invitations")
            if invitations_elem is None:
                invitations_elem = ET.SubElement(group_elem, "invitations")

            existing_invites = [i.text for i in invitations_elem.findall("invite")]
            if invited_user not in existing_invites:
                ET.SubElement(invitations_elem, "invite").text = invited_user

            indent(root)
            tree.write(GROUPS_FILE, encoding="utf-8", xml_declaration=True)
            return True
    return False


def get_invitations(username):
    """Return a list of groups that invited this user"""
    if not os.path.exists(GROUPS_FILE):
        return []

    tree = ET.parse(GROUPS_FILE)
    root = tree.getroot()
    invitations = []

    for group_elem in root.findall("group"):
        name_elem = group_elem.find("name")
        if name_elem is None:
            continue
        group_name = name_elem.text

        invitations_elem = group_elem.find("invitations")
        if invitations_elem is not None:
            for invite in invitations_elem.findall("invite"):
                if invite.text == username:
                    invitations.append(group_name)

    return invitations

