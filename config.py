import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY') or 'supersecretkey'
    SQLALCHEMY_DATABASE_URI = 'mysql+pymysql://root:Geeta123@localhost/lost_found_db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False