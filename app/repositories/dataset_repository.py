from app.database.connection import get_database
from app.schemas.dataset import Dataset

def get_dataset_collection():
    database = get_database()
    collection = database["datasets"]

    collection.create_index("dataset_id", unique=True, name="unique_dataset_id")
    return collection

def create_dataset(dataset: Dataset):
    collection =  get_dataset_collection()
    dataset_data = dataset.model_dump(mode="python")
    collection.insert_one(dataset_data)
    return dataset

def get_dataset(dataset_id:str):
    collection = get_dataset_collection()

    return collection.find_one({"dataset_id": dataset_id})