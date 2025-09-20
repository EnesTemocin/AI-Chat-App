import os
import xml.etree.ElementTree as ET
from datetime import datetime
from services.utils import indent


BASE_DIR = "ai_replies"

def _get_user_file(username):
    os.makedirs(BASE_DIR, exist_ok=True)
    return os.path.join(BASE_DIR, f"{username}.xml")

def get_user_history(username):
    path = _get_user_file(username)
    if not os.path.exists(path):
        return []

    tree = ET.parse(path)
    root = tree.getroot()
    history = []
    for msg in root.findall("message"):
        role = msg.find("role").text
        content = msg.find("content").text
        timestamp = msg.find("timestamp").text
        history.append({
            "role": role,
            "content": content,
            "timestamp": timestamp
        })
    return history

def save_user_message(username, role, content):
    path = _get_user_file(username)
    
    if os.path.exists(path):
        tree = ET.parse(path)
        root = tree.getroot()
    else:
        root = ET.Element("conversation")
        tree = ET.ElementTree(root)

    msg = ET.SubElement(root, "message")
    ET.SubElement(msg, "role").text = role
    ET.SubElement(msg, "content").text = content
    ET.SubElement(msg, "timestamp").text = datetime.utcnow().isoformat()

    indent(root)

    tree.write(path, encoding="utf-8", xml_declaration=True)
