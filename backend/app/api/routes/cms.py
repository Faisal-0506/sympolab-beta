from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.inspection import inspect
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.db.session import get_db
from app.models import (
    ContactInquiry, ContactSettings, ContentBlock, HowWeWorkStep,
    Service, ServiceFeature, SiteSection, TeamMember,
)

router = APIRouter(prefix="/cms", tags=["CMS Content"])

# Public visitors can read published website content. Only authenticated admins
# can create, update or delete CMS records.
RESOURCES = {
    "sections": (SiteSection, "is_enabled"),
    "blocks": (ContentBlock, "is_published"),
    "services": (Service, "is_published"),
    "service-features": (ServiceFeature, None),
    "process-steps": (HowWeWorkStep, "is_published"),
    "team": (TeamMember, "is_published"),
    "contact-settings": (ContactSettings, None),
    "inquiries": (ContactInquiry, None),
}

READ_ONLY_FIELDS = {"id", "created_at", "updated_at"}
PUBLIC_WRITABLE_INQUIRY_FIELDS = {"name", "email", "phone", "service", "project_details"}


def serialize(instance: Any) -> dict[str, Any]:
    data = {
        column.key: getattr(instance, column.key)
        for column in inspect(instance).mapper.column_attrs
    }
    if isinstance(instance, Service):
        data["features"] = [
            serialize(feature) for feature in instance.features
        ]
    return data


def get_resource(resource: str):
    if resource not in RESOURCES:
        raise HTTPException(status_code=404, detail="CMS resource not found")
    return RESOURCES[resource]


@router.get("/{resource}")
def list_content(
    resource: str,
    db: Session = Depends(get_db),
) -> list[dict[str, Any]]:
    model, published_field = get_resource(resource)
    statement = select(model)
    if published_field:
        statement = statement.where(getattr(model, published_field).is_(True))
    if resource == "inquiries":
        raise HTTPException(status_code=404, detail="CMS resource not found")
    if resource == "contact-settings":
        # Contact details are public website content.
        pass
    statement = statement.order_by(model.id)
    return [serialize(item) for item in db.scalars(statement).all()]


@router.post("/inquiries", status_code=status.HTTP_201_CREATED)
def create_inquiry(payload: dict[str, Any], db: Session = Depends(get_db)):
    clean = {key: value for key, value in payload.items() if key in PUBLIC_WRITABLE_INQUIRY_FIELDS}
    required = {"name", "email", "project_details"}
    if not required.issubset(clean) or any(not str(clean[key]).strip() for key in required):
        raise HTTPException(status_code=422, detail="Name, email and project_details are required")
    inquiry = ContactInquiry(**clean)
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return serialize(inquiry)


@router.get("/admin/inquiries")
def admin_list_inquiries(
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
) -> list[dict[str, Any]]:
    statement = select(ContactInquiry).order_by(ContactInquiry.created_at.desc())
    return [serialize(item) for item in db.scalars(statement).all()]


@router.get("/admin/{resource}")
def admin_list_content(
    resource: str,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
) -> list[dict[str, Any]]:
    model, _ = get_resource(resource)
    if resource == "inquiries":
        statement = select(ContactInquiry).order_by(ContactInquiry.created_at.desc())
    else:
        statement = select(model).order_by(model.id)
    return [serialize(item) for item in db.scalars(statement).all()]



@router.post("/admin/{resource}", status_code=status.HTTP_201_CREATED)
def admin_create_content(
    resource: str,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    model, _ = get_resource(resource)
    if resource in {"inquiries", "service-features"}:
        raise HTTPException(status_code=405, detail="This resource cannot be created here")
    allowed = {column.key for column in inspect(model).mapper.column_attrs} - READ_ONLY_FIELDS
    clean = {key: value for key, value in payload.items() if key in allowed}
    features = payload.get("features") if resource == "services" else None
    try:
        item = model(**clean)
        if resource == "services" and features is not None:
            item.features = [
                ServiceFeature(**{key: value for key, value in feature.items()
                                  if key in {"title", "description", "sort_order"}})
                for feature in features
            ]
        db.add(item)
        db.commit()
        db.refresh(item)
        return serialize(item)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=422, detail="Invalid CMS data")


@router.patch("/admin/{resource}/{record_id}")
def admin_update_content(
    resource: str,
    record_id: int,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    model, _ = get_resource(resource)
    item = db.get(model, record_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")
    if resource == "inquiries":
        allowed = {"status"}
    else:
        allowed = {column.key for column in inspect(model).mapper.column_attrs} - READ_ONLY_FIELDS
    features = payload.get("features") if resource == "services" else None
    for key, value in payload.items():
        if key in allowed:
            setattr(item, key, value)
    if resource == "services" and features is not None:
        item.features = [
            ServiceFeature(**{key: value for key, value in feature.items()
                              if key in {"title", "description", "sort_order"}})
            for feature in features
        ]
    try:
        db.commit()
        db.refresh(item)
        return serialize(item)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=422, detail="Invalid CMS data")


@router.delete("/admin/{resource}/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def admin_delete_content(
    resource: str,
    record_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    model, _ = get_resource(resource)
    if resource == "inquiries":
        raise HTTPException(status_code=405, detail="Inquiries should be archived, not deleted")
    item = db.get(model, record_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")
    db.delete(item)
    db.commit()
    return None


@router.get("/{resource}/{record_id}")
def get_content(
    resource: str,
    record_id: int,
    db: Session = Depends(get_db),
):
    model, published_field = get_resource(resource)
    if resource == "inquiries":
        raise HTTPException(status_code=404, detail="CMS resource not found")
    item = db.get(model, record_id)
    if not item or (published_field and not getattr(item, published_field)):
        raise HTTPException(status_code=404, detail="Content not found")
    return serialize(item)


@router.post("/{resource}", status_code=status.HTTP_201_CREATED)
def create_content(
    resource: str,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    model, _ = get_resource(resource)
    if resource == "inquiries":
        raise HTTPException(status_code=405, detail="Use the public inquiry endpoint")
    allowed = {column.key for column in inspect(model).mapper.column_attrs} - READ_ONLY_FIELDS
    clean = {key: value for key, value in payload.items() if key in allowed}
    try:
        item = model(**clean)
        db.add(item)
        db.commit()
        db.refresh(item)
        return serialize(item)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=422, detail="Invalid CMS data")


@router.patch("/{resource}/{record_id}")
def update_content(
    resource: str,
    record_id: int,
    payload: dict[str, Any],
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    model, _ = get_resource(resource)
    if resource == "inquiries":
        allowed = {"status"}
    else:
        allowed = {column.key for column in inspect(model).mapper.column_attrs} - READ_ONLY_FIELDS
    item = db.get(model, record_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")
    for key, value in payload.items():
        if key in allowed:
            setattr(item, key, value)
    try:
        db.commit()
        db.refresh(item)
        return serialize(item)
    except Exception:
        db.rollback()
        raise HTTPException(status_code=422, detail="Invalid CMS data")


@router.delete("/{resource}/{record_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_content(
    resource: str,
    record_id: int,
    db: Session = Depends(get_db),
    _admin=Depends(get_current_admin),
):
    model, _ = get_resource(resource)
    if resource == "inquiries":
        # Inquiries should be retained; change their status instead.
        raise HTTPException(status_code=405, detail="Inquiries cannot be deleted")
    item = db.get(model, record_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")
    db.delete(item)
    db.commit()
    return None
