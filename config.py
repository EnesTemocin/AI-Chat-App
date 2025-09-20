import re

class Config:
    SECRET_KEY = "secret!"


# File paths
XML_FILE = "chat.xml"
USER_FILE = "users.xml"
GROUPS_FILE = "groups.xml"

# Username validation regex
USERNAME_REGEX = re.compile(r"^[A-Za-z0-9_çğıöşüÇĞİÖŞÜ]{3,20}$")

# Online users dictionary (username → session_id)
online_users = {}
