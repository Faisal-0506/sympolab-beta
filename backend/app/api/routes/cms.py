from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.inspection import inspect
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin
from app.db.session import get_db
from app.models import (
    ContactInquiry,
    ContactSettings,
    ContentBlock,
    HowWeWorkStep,
    Service,
    ServiceFeature,
    SiteSection,
    TeamMember,
)
from app.schemas.cms import InquiryCreate

router = APIRouter(prefix="/cms", tags=["CMS Content"])

# Resource model and the field that controls public visibility.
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
FEATURE_FIELDS = {"title", "description", "sort_order"}


def serialize(instance: Any) -> dict[str, Any]:
    data = {
        column.key: getattr(instance, column.key)
        for column in inspect(instance).mapper.column_attrs
    }
    if isinstance(instance, Service):
        data["features"] = [serialize(feature) for feature in instance.features]
    return data


def get_resource(resource: str):
    if resource not in RESOURCES:
        raise HTTPException(status_code=404, detail="CMS resource not found")
    return RESOURCES[resource]


def ordered_query(model):
    return select(model).order_by(model.id)


# Admin-only endpoints ------------------------------------------------------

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
        statement = ordered_query(model)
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
        raise HTTPException(status_code=405, detail="Use the dedicated endpoint for this resource")

    allowed = {column.key for column in inspect(model).mapper.column_attrs} - READ_ONLY_FIELDS
    clean = {key: value for key, value in payload.items() if key in allowed}
    features = payload.get("features") if resource == "services" else None

    try:
        item = model(**clean)
        if features is not None:
            item.features = [
                ServiceFeature(**{key: value for key, value in feature.items() if key in FEATURE_FIELDS})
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
    if resource == "service-features":
        raise HTTPException(status_code=405, detail="Edit features through their parent service")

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

    try:
        if features is not None:
            item.features = [
                ServiceFeature(**{key: value for key, value in feature.items() if key in FEATURE_FIELDS})
                for feature in features
            ]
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
    if resource in {"inquiries", "service-features"}:
        raise HTTPException(status_code=405, detail="This resource cannot be deleted directly")

    item = db.get(model, record_id)
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")

    db.delete(item)
    db.commit()
    return None


# Public read endpoints -----------------------------------------------------

# Public read endpoints -----------------------------------------------------

@router.get("/{resource}")
def list_content(resource: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    model, published_field = get_resource(resource)
    if resource == "inquiries":
        raise HTTPException(status_code=404, detail="CMS resource not found")

    if resource == "service-features":
        statement = (
            select(ServiceFeature)
            .join(Service, Service.id == ServiceFeature.service_id)
            .where(Service.is_published.is_(True))
            .order_by(ServiceFeature.sort_order, ServiceFeature.id)
        )
    else:
        statement = ordered_query(model)
        if published_field:
            statement = statement.where(getattr(model, published_field).is_(True))

    return [serialize(item) for item in db.scalars(statement).all()]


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
    if not item:
        raise HTTPException(status_code=404, detail="Content not found")

    if published_field and not getattr(item, published_field):
        raise HTTPException(status_code=404, detail="Content not found")
    if resource == "service-features" and not item.service.is_published:
        raise HTTPException(status_code=404, detail="Content not found")

    return serialize(item)




# Visitor contact form ------------------------------------------------------

@router.post("/inquiries", status_code=status.HTTP_201_CREATED)
def create_inquiry(payload: InquiryCreate, db: Session = Depends(get_db)):
    inquiry = ContactInquiry(**payload.model_dump())
    db.add(inquiry)
    db.commit()
    db.refresh(inquiry)
    return serialize(inquiry)


