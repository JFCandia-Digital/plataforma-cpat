import pytest
from sqlalchemy import delete
from app import create_app
from config import db
from models import DocumentModel

@pytest.fixture(scope="session")
def flask_app():
    app = create_app("sqlite:///data.db")
    client = app.test_client()

    ctx = app.test_request_context()
    ctx.push()

    yield client

    ctx.pop()

@pytest.fixture(scope="session")
def app_with_db(flask_app):
    db.create_all()

    yield flask_app

    db.session.commit()
    db.drop_all()

@pytest.fixture
def app_with_data(app_with_db):

    document = DocumentModel()
    document.filename = "test.pdf"
    document.user_id = 1
    document.s3_url = "https://dgd-test-bucket.s3.us-east-2.amazonaws.com/test.pdf"
    db.session.add(document)
    db.session.commit()

    yield app_with_db

    db.session.execute(delete(DocumentModel))
    db.session.commit()