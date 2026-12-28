import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_current_admin
from app.core.security import create_access_token, hash_password
from app.db.session import Base, get_db
from app.main import app
from app.models import AdminUser


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    Base.metadata.create_all(bind=engine)

    with TestingSessionLocal() as db:
        db.add(
            AdminUser(
                email="cms-admin@example.com",
                full_name="CMS Test Admin",
                password_hash=hash_password("test-password"),
                is_active=True,
            )
        )
        db.commit()

    def override_get_db():
        with TestingSessionLocal() as db:
            yield db

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def admin_headers():
    token = create_access_token("cms-admin@example.com")
    return {"Authorization": f"Bearer {token}"}


def test_admin_resource_route_is_not_captured_by_public_route(client, admin_headers):
    response = client.get("/api/v1/cms/admin/services", headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == []


def test_admin_resource_requires_authentication(client):
    response = client.get("/api/v1/cms/admin/services")
    assert response.status_code == 401


def test_public_inquiry_is_validated_and_saved(client):
    invalid = client.post(
        "/api/v1/cms/inquiries",
        json={
            "name": "Visitor",
            "email": "not-an-email",
            "project_details": "Need a website",
        },
    )
    assert invalid.status_code == 422

    response = client.post(
        "/api/v1/cms/inquiries",
        json={
            "name": "Visitor",
            "email": "visitor@example.com",
            "service": "Web application development",
            "project_details": "Need a website",
        },
    )
    assert response.status_code == 201
    assert response.json()["email"] == "visitor@example.com"
    assert response.json()["status"] == "new"


def test_service_crud_and_publication_filter(client, admin_headers):
    created = client.post(
        "/api/v1/cms/admin/services",
        headers=admin_headers,
        json={
            "title": "Website development",
            "slug": "website-development",
            "short_description": "Custom websites",
            "description": "A full service description",
            "is_published": False,
            "features": [{"title": "Responsive design", "description": "Works on all screens"}],
        },
    )
    assert created.status_code == 201
    service_id = created.json()["id"]
    assert len(created.json()["features"]) == 1

    public_list = client.get("/api/v1/cms/services")
    assert public_list.status_code == 200
    assert public_list.json() == []

    published = client.patch(
        f"/api/v1/cms/admin/services/{service_id}",
        headers=admin_headers,
        json={"is_published": True},
    )
    assert published.status_code == 200
    assert published.json()["is_published"] is True

    public_list = client.get("/api/v1/cms/services")
    assert len(public_list.json()) == 1

    deleted = client.delete(
        f"/api/v1/cms/admin/services/{service_id}",
        headers=admin_headers,
    )
    assert deleted.status_code == 204
