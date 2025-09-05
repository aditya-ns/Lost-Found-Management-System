from app import db
from sqlalchemy import Enum
from datetime import datetime

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)

class Admin(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(255), nullable=False)

class LostItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    lost_date = db.Column(db.Date, nullable=False)
    lost_location = db.Column(db.String(255), nullable=False)
    status = db.Column(Enum('pending', 'found', 'claimed', name='lost_status'), default='pending')

class FoundItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    item_name = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    found_date = db.Column(db.Date, nullable=False)
    found_location = db.Column(db.String(255), nullable=False)
    status = db.Column(Enum('unclaimed', 'matched', 'returned', name='found_status'), default='unclaimed')