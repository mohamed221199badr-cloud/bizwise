from fastapi import APIRouter, Depends, status
from fastapi.responses import JSONResponse
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.session import get_db
from models import ResponseSignal
from modules.identity import Business, Membership, MembershipRole
from modules.schemas import BusinessCreateRequest, BusinessUpdateRequest
from modules.security import get_current_user

businesses_router = APIRouter(prefix="/api/v1/businesses", tags=["api_v1", "businesses"])


def business_payload(business: Business, role: MembershipRole):
    return {
        "id": business.id,
        "name": business.name,
        "slug": business.slug,
        "description": business.description,
        "status": business.status,
        "role": role.value,
    }


def get_membership(db: Session, user_id: str, business_id: str):
    return db.scalar(
        select(Membership).where(
            Membership.user_id == user_id,
            Membership.business_id == business_id,
        )
    )


@businesses_router.post("")
def create_business(payload: BusinessCreateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    if db.scalar(select(Business).where(Business.slug == payload.slug)):
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={"signal": ResponseSignal.BUSINESS_ALREADY_EXISTS.value},
        )
    business = Business(name=payload.name.strip(), slug=payload.slug, description=payload.description)
    db.add(business)
    db.flush()
    membership = Membership(business_id=business.id, user_id=current_user.id, role=MembershipRole.OWNER)
    db.add(membership)
    db.commit()
    db.refresh(business)
    return JSONResponse(
        status_code=status.HTTP_201_CREATED,
        content={"signal": ResponseSignal.BUSINESS_CREATED.value, "business": business_payload(business, MembershipRole.OWNER)},
    )


@businesses_router.get("")
def list_my_businesses(current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    rows = db.execute(
        select(Business, Membership.role)
        .join(Membership, Membership.business_id == Business.id)
        .where(Membership.user_id == current_user.id)
        .order_by(Business.created_at)
    ).all()
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "signal": ResponseSignal.BUSINESS_LIST.value,
            "businesses": [business_payload(business, role) for business, role in rows],
        },
    )


@businesses_router.get("/{business_id}")
def get_business(business_id: str, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    membership = get_membership(db, current_user.id, business_id)
    if membership is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"signal": ResponseSignal.BUSINESS_NOT_FOUND.value},
        )
    business = db.get(Business, business_id)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"signal": ResponseSignal.BUSINESS_FOUND.value, "business": business_payload(business, membership.role)},
    )


@businesses_router.patch("/{business_id}")
def update_business(business_id: str, payload: BusinessUpdateRequest, current_user=Depends(get_current_user), db: Session = Depends(get_db)):
    if isinstance(current_user, JSONResponse):
        return current_user
    membership = get_membership(db, current_user.id, business_id)
    if membership is None:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND,
            content={"signal": ResponseSignal.BUSINESS_NOT_FOUND.value},
        )
    if membership.role not in (MembershipRole.OWNER, MembershipRole.ADMIN):
        return JSONResponse(
            status_code=status.HTTP_403_FORBIDDEN,
            content={"signal": ResponseSignal.FORBIDDEN.value},
        )
    business = db.get(Business, business_id)
    if payload.name is not None:
        business.name = payload.name.strip()
    if payload.description is not None:
        business.description = payload.description
    db.commit()
    db.refresh(business)
    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={"signal": ResponseSignal.BUSINESS_UPDATED.value, "business": business_payload(business, membership.role)},
    )
