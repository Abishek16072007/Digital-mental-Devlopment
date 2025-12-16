import os

class Config:
    # Secret key for session management
    SECRET_KEY = os.urandom(24)

    # (Optional) Database URI → example with SQLite
    SQLALCHEMY_DATABASE_URI = "sqlite:///mindmate.db"
    SQLALCHEMY_TRACK_MODIFICATIONS = False
