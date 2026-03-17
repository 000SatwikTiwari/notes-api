from pymongo import MongoClient
from app.config.settings import MONGO_URL

client = MongoClient(MONGO_URL)
db = client["notesdb"]

users = db["users"] # all users registered
pending = db["pending_users"] # temporary 
notes = db["notes"] # notes add
refresh_tokens = db["refresh_tokens"]
