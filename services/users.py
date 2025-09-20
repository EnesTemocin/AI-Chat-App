import os
import xml.etree.ElementTree as ET
from werkzeug.security import generate_password_hash, check_password_hash
from config import USER_FILE
from .utils import indent


def validate_user(username, password):
    if not os.path.exists(USER_FILE):
        return False
    tree = ET.parse(USER_FILE)
    root = tree.getroot()
    for user in root.findall("user"):
        uname = user.find("username").text.strip()
        pword = user.find("password").text.strip()
        if uname == username and check_password_hash(pword, password):
            return True
    return False


def user_exists(username):
    if not os.path.exists(USER_FILE):
        return False
    tree = ET.parse(USER_FILE)
    root = tree.getroot()
    for user in root.findall("user"):
        uname = user.find("username").text.strip()
        if uname == username:
            return True
    return False


def add_user(username, password):
    if not os.path.exists(USER_FILE):
        root = ET.Element("users")
        ET.ElementTree(root).write(USER_FILE)

    tree = ET.parse(USER_FILE)
    root = tree.getroot()

    user_elem = ET.SubElement(root, "user")
    ET.SubElement(user_elem, "username").text = username
    ET.SubElement(user_elem, "password").text = generate_password_hash(password)

    indent(root)
    tree.write(USER_FILE, encoding="utf-8", xml_declaration=True)


def load_users():
    if not os.path.exists(USER_FILE):
        return []
    tree = ET.parse(USER_FILE)
    root = tree.getroot()
    users = []
    for user in root.findall("user"):
        uname = user.find("username").text.strip()
        users.append(uname)
    return users
