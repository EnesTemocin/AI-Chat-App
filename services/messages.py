import os
import xml.etree.ElementTree as ET
from datetime import datetime
from config import XML_FILE
from .utils import indent


def save_message(sender, message, recipient=None):
    """Append message to XML file"""
    if recipient:
        filename = get_chat_file(sender, recipient)
    else:
        filename = XML_FILE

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


def load_messages(user1=None, user2=None):
    """Load all messages from XML"""
    if user1 and user2:
        chat_file = get_chat_file(user1, user2)
    else:
        chat_file = XML_FILE
    if not os.path.exists(chat_file):
        return []

    tree = ET.parse(chat_file)
    root = tree.getroot()
    messages = []
    for msg in root.findall("message"):
        sender = msg.find("sender").text
        ts_iso = msg.find("timestamp").text or ""
        text = msg.find("text").text

        try:
            dt = datetime.fromisoformat(ts_iso)
            time_pretty = dt.strftime("%H:%M")
            epoch = int(dt.timestamp() * 1000)
        except:
            time_pretty = ts_iso
            epoch = 0

        messages.append({"sender": sender, "timestamp": time_pretty, "epoch":epoch, "text": text})
    return messages


def load_group_messages(group_name):
    """Load messages from a specific group chat"""
    filepath = os.path.join("group_chats", f"{group_name}.xml")
    if not os.path.exists(filepath):
        return []

    tree = ET.parse(filepath)
    root = tree.getroot()
    messages = []
    for msg in root.findall("message"):
        sender = msg.find("sender").text
        timestamp = msg.find("timestamp").text
        text = msg.find("text").text

        try:
            dt = datetime.fromisoformat(timestamp)
            time_pretty = dt.strftime("%H:%M")
        except:
            time_pretty = timestamp

        messages.append({
            "sender": sender,
            "timestamp": time_pretty,
            "text": text,
            "group": group_name
        })
    return messages


def get_chat_file(user1=None, user2=None):
    """Return XML file path for global or private chat"""
    if user1 and user2:  # private chat
        users = sorted([user1, user2])
        os.makedirs("private_chats", exist_ok=True)
        return os.path.join("private_chats", f"{users[0]}_{users[1]}.xml")
    return XML_FILE  # global chat


def load_last_messages(current_user):
    """Return dict of {other_user: last_message_dict} for all private chats"""
    chats_dir = "private_chats"
    if not os.path.exists(chats_dir):
        return {}

    last_messages = {}
    for filename in os.listdir(chats_dir):
        if filename.endswith(".xml"):
            user1, user2 = filename.replace(".xml", "").split("_")
            if current_user not in (user1, user2):
                continue

            other_user = user2 if user1 == current_user else user1
            file_path = os.path.join(chats_dir, filename)

            try:
                tree = ET.parse(file_path)
                root = tree.getroot()
                msgs = root.findall("message")
                if msgs:
                    last_msg = msgs[-1]
                    ts_iso = last_msg.find("timestamp").text

                    try:
                        dt = datetime.fromisoformat(ts_iso)
                        time_pretty = dt.strftime("%H:%M")
                        epoch = int(dt.timestamp() * 1000)
                    except:
                        time_pretty = ts_iso
                        epoch = 0
                    last_messages[other_user] = {
                        "sender": last_msg.find("sender").text,
                        "timestamp": time_pretty,
                        "epoch": epoch,
                        "sorting_time": datetime.now().timestamp(),
                        "text": last_msg.find("text").text,
                    }
            except Exception as e:
                print(f"⚠️ Error reading {filename}: {e}")
                continue

    return last_messages

