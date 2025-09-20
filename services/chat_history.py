from datetime import datetime
import os
import xml.etree.ElementTree as ET

from config import GROUPS_FILE
from services.groups import safe_filename

PRIVATE_DIR = "private_chats"
GROUP_DIR = "group_chats"

def load_all_messages(username: str, perspective_only=False, for_ai=False) -> str:
    username_lower = username.lower()
    history = []

    # --- Private chats ---
    if os.path.exists(PRIVATE_DIR):
        for file in os.listdir(PRIVATE_DIR):
            if not file.endswith(".xml"):
                continue

            participants = [p.lower() for p in file.replace(".xml", "").split("_")]
            if username_lower not in participants:
                continue

            path = os.path.join(PRIVATE_DIR, file)
            tree = ET.parse(path)
            root = tree.getroot()

            for msg_elem in root.findall("message"):
                sender = msg_elem.find("sender").text
                text = msg_elem.find("text").text
                timestamp = msg_elem.find("timestamp").text

                if perspective_only and sender.lower() != username_lower:
                    continue

                try:
                    dt = datetime.fromisoformat(timestamp)
                    ts_str = dt.strftime("%Y-%m-%d %H:%M")
                except Exception:
                    ts_str = timestamp

                if for_ai:
                    history.append(f"{sender} said: {text}") # On {ts_str},
                else:
                    history.append(f"[{ts_str}] {sender}: {text}")

    # --- Groups this user belongs to ---
    user_groups = []
    if os.path.exists(GROUPS_FILE):
        tree = ET.parse(GROUPS_FILE)
        root = tree.getroot()
        for group_elem in root.findall("group"):
            group_name = group_elem.find("name").text
            members = [m.text.lower() for m in group_elem.find("members").findall("member")]
            if username_lower in members:
                user_groups.append(group_name)

    # --- Group chats ---
    if os.path.exists(GROUP_DIR):
        for file in os.listdir(GROUP_DIR):
            if not file.endswith(".xml"):
                continue

            # recover actual group name from filename
            for g in user_groups:
                if safe_filename(g) == file:
                    path = os.path.join(GROUP_DIR, file)
                    tree = ET.parse(path)
                    root = tree.getroot()

                    for msg_elem in root.findall("message"):
                        sender = msg_elem.find("sender").text
                        text = msg_elem.find("text").text
                        timestamp = msg_elem.find("timestamp").text

                        try:
                            dt = datetime.fromisoformat(timestamp)
                            ts_str = dt.strftime("%Y-%m-%d %H:%M")
                        except Exception:
                            ts_str = timestamp

                        if for_ai:
                            history.append(f"{sender} said: {text}") # On {ts_str}, 
                        else:
                            history.append(f"[{ts_str}] {sender}: {text}")

    # --- Sort by timestamp ---
    def extract_timestamp(entry: str):
        try:
            if entry.startswith("[") and "]" in entry:
                return entry.split("]")[0].strip("[")
            elif entry.startswith("On "):
                return entry.split(",")[0].replace("On ", "").strip()
            return "9999-99-99 99:99"
        except Exception:
            return "9999-99-99 99:99"

    history.sort(key=extract_timestamp)
    return "\n".join(history)


def get_all_users():
    """
    Collect all unique usernames from private chat XML files.
    Assumes files are stored as private_chats/{user}.xml
    """
    users = set()
    if os.path.exists(PRIVATE_DIR):
        for filename in os.listdir(PRIVATE_DIR):
            if filename.endswith(".xml"):
                # Add both participants from filename
                parts = filename.replace(".xml", "").split("_")
                for p in parts:
                    users.add(p.strip())
                # Also parse messages to collect any other senders
                filepath = os.path.join(PRIVATE_DIR, filename)
                try:
                    tree = ET.parse(filepath)
                    root = tree.getroot()
                    for msg in root.findall("message"):
                        sender = msg.find("sender")
                        if sender is not None and sender.text:
                            users.add(sender.text.strip())
                except Exception:
                    continue
    return sorted(users)


def get_all_groups():
    """
    Collect all group names from group chat XML files.
    Assumes files are stored as group_chats/{group_name}.xml
    """
    groups = set()

    if os.path.exists(GROUP_DIR):
        for filename in os.listdir(GROUP_DIR):
            if filename.endswith(".xml"):
                name = os.path.splitext(filename)[0]
                groups.add(name)

    return sorted(groups)
