import tempfile
import os
import pytest
from app import create_app, db

@pytest.fixture()
def app():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    class TestConfig:
        TESTING = True
        SECRET_KEY = "test"
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + path
        SQLALCHEMY_TRACK_MODIFICATIONS = False
        AI_API_KEY = ""
        AI_API_URL = ""
        AI_MODEL = ""
    app = create_app(TestConfig)
    with app.app_context():
        db.drop_all()
        db.create_all()
    yield app
    os.unlink(path)

@pytest.fixture()
def client(app):
    return app.test_client()

def test_home(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"Finance Advisor Bot" in response.data

def test_register_and_login(client):
    response = client.post("/register", data={
        "name": "Test User",
        "email": "test@example.com",
        "password": "password123"
    }, follow_redirects=True)
    assert response.status_code == 200
    assert b"Hello, Test User" in response.data

def test_protected_dashboard(client):
    response = client.get("/dashboard")
    assert response.status_code == 302
