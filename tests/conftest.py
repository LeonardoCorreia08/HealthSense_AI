import pytest

from healthsense_ai.storage import configure_database, init_db


@pytest.fixture(autouse=True)
def isolated_database(tmp_path):
    database_file = tmp_path / "healthsense-test.sqlite3"
    configure_database("sqlite:///" + str(database_file).replace("\\", "/"))
    init_db()
    yield
