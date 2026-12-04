import os
from dotenv import load_dotenv

from pymongo import MongoClient
from pymongo.database import Database

load_dotenv()

client: MongoClient | None = None
databse: Database | None = None

def connect_to_database(database_name: str | None = None):
    global client, database

    mongo_uri = os.getenv("MONGODB_URI")
    database_name = database_name or os.getenv("MONGODB_DATABASE", "data_pipeline")

    if not mongo_uri:
        raise ValueError("MONGODB_URI environment variable is missing")

    client = MongoClient(mongo_uri)
    client.admin.command("ping")

    database = client[database_name]

    print(f"Connected to MongoDB database: {database_name}")

def close_database_connection():
    global client, database

    if client is not None:
        client.close()

    client = None
    database = None

def get_database() -> Database:
    if database is None:
        raise RuntimeError("Database connection has not been established")

    return database
