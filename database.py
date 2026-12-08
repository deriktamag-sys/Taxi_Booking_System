"""Compatibility import for older project files."""
from app.database import Database


def connect_db():
    return Database().connect()
