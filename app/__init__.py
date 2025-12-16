from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from config import Config

db = SQLAlchemy()  # only once here

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)  # initialize SQLAlchemy with app

    # Import routes
    from app import routes
    routes.init_app(app)  # we'll adjust routes.py to accept app

    return app
