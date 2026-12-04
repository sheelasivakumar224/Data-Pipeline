import os

import pytest
from app.database.connection import connect_to_database, close_database_connection, get_database

@pytest.fixture
def test_database():
    database_name = os.getenv("MONGODB_TEST_DATABASE", "test_data_pipeline")

    connect_to_database(database_name)
    database = get_database()
    database.client.drop_database(database.name)

    yield database

    database.client.drop_database(database.name)
    close_database_connection()