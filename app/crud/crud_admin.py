from sqlalchemy.orm import Session
from typing import List, Optional, Type, TypeVar, Generic
from fastapi import HTTPException, status

from app.models.models import WoodTheme, Cabinet, Guide, InkBatch, InkPad, Reservation
from app.schemas.schemas import (
    WoodThemeCreate, WoodThemeUpdate,
    CabinetCreate, CabinetUpdate,
    GuideCreate, GuideUpdate,
    InkBatchCreate, InkBatchUpdate,
    InkPadCreate, InkPadUpdate,
    CANCEL_TRIGGER_STATUSES
)

ModelType = TypeVar("ModelType")
CreateSchemaType = TypeVar("CreateSchemaType")
UpdateSchemaType = TypeVar("UpdateSchemaType")


class CRUDBase(Generic[ModelType, CreateSchemaType, UpdateSchemaType]):
    def __init__(self, model: Type[ModelType]):
        self.model = model

    def get(self, db: Session, id: int) -> Optional[ModelType]:
        return db.query(self.model).filter(self.model.id == id).first()

    def get_multi(self, db: Session, skip: int = 0, limit: int = 100) -> List[ModelType]:
        return db.query(self.model).offset(skip).limit(limit).all()

    def create(self, db: Session, obj_in: CreateSchemaType) -> ModelType:
        obj_in_data = obj_in.model_dump()
        db_obj = self.model(**obj_in_data)
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def update(
        self,
        db: Session,
        *,
        db_obj: ModelType,
        obj_in: UpdateSchemaType
    ) -> ModelType:
        obj_data = db_obj.__dict__
        update_data = obj_in.model_dump(exclude_unset=True)
        for field in obj_data:
            if field in update_data:
                setattr(db_obj, field, update_data[field])
        db.add(db_obj)
        db.commit()
        db.refresh(db_obj)
        return db_obj

    def remove(self, db: Session, *, id: int) -> ModelType:
        obj = db.query(self.model).get(id)
        if not obj:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"{self.model.__name__} not found"
            )
        db.delete(obj)
        db.commit()
        return obj


class CRUDWoodTheme(CRUDBase[WoodTheme, WoodThemeCreate, WoodThemeUpdate]):
    def create(self, db: Session, obj_in: WoodThemeCreate) -> WoodTheme:
        existing = db.query(WoodTheme).filter(WoodTheme.name == obj_in.name).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该木版主题已存在"
            )
        return super().create(db, obj_in)

    def update(
        self,
        db: Session,
        *,
        db_obj: WoodTheme,
        obj_in: WoodThemeUpdate
    ) -> WoodTheme:
        if obj_in.name and obj_in.name != db_obj.name:
            existing = db.query(WoodTheme).filter(WoodTheme.name == obj_in.name).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该木版主题已存在"
                )
        return super().update(db, db_obj=db_obj, obj_in=obj_in)


class CRUDCabinet(CRUDBase[Cabinet, CabinetCreate, CabinetUpdate]):
    def create(self, db: Session, obj_in: CabinetCreate) -> Cabinet:
        existing = db.query(Cabinet).filter(Cabinet.location == obj_in.location).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该柜位已存在"
            )
        return super().create(db, obj_in)

    def update(
        self,
        db: Session,
        *,
        db_obj: Cabinet,
        obj_in: CabinetUpdate
    ) -> Cabinet:
        if obj_in.location and obj_in.location != db_obj.location:
            existing = db.query(Cabinet).filter(Cabinet.location == obj_in.location).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该柜位已存在"
                )
        return super().update(db, db_obj=db_obj, obj_in=obj_in)

    def check_cabinet_conflict(self, db: Session, cabinet_id: int, exclude_pad_id: Optional[int] = None) -> List[InkPad]:
        query = db.query(InkPad).filter(
            InkPad.cabinet_id == cabinet_id,
            InkPad.status == "待领出",
            InkPad.is_active == True
        )
        if exclude_pad_id:
            query = query.filter(InkPad.id != exclude_pad_id)
        return query.all()


class CRUDGuide(CRUDBase[Guide, GuideCreate, GuideUpdate]):
    def create(self, db: Session, obj_in: GuideCreate) -> Guide:
        existing = db.query(Guide).filter(Guide.name == obj_in.name).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该讲解员已存在"
            )
        return super().create(db, obj_in)

    def update(
        self,
        db: Session,
        *,
        db_obj: Guide,
        obj_in: GuideUpdate
    ) -> Guide:
        if obj_in.name and obj_in.name != db_obj.name:
            existing = db.query(Guide).filter(Guide.name == obj_in.name).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该讲解员已存在"
                )
        return super().update(db, db_obj=db_obj, obj_in=obj_in)


class CRUDInkBatch(CRUDBase[InkBatch, InkBatchCreate, InkBatchUpdate]):
    def create(self, db: Session, obj_in: InkBatchCreate) -> InkBatch:
        existing = db.query(InkBatch).filter(InkBatch.batch_number == obj_in.batch_number).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该墨垫批次已存在"
            )
        return super().create(db, obj_in)

    def update(
        self,
        db: Session,
        *,
        db_obj: InkBatch,
        obj_in: InkBatchUpdate
    ) -> InkBatch:
        if obj_in.batch_number and obj_in.batch_number != db_obj.batch_number:
            existing = db.query(InkBatch).filter(InkBatch.batch_number == obj_in.batch_number).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该墨垫批次已存在"
                )
        return super().update(db, db_obj=db_obj, obj_in=obj_in)


class CRUDInkPad(CRUDBase[InkPad, InkPadCreate, InkPadUpdate]):
    def create(self, db: Session, obj_in: InkPadCreate) -> InkPad:
        existing = db.query(InkPad).filter(InkPad.pad_number == obj_in.pad_number).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该拓包编号已存在"
            )

        theme = db.query(WoodTheme).filter(WoodTheme.id == obj_in.theme_id).first()
        if not theme:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="木版主题不存在"
            )

        cabinet = db.query(Cabinet).filter(Cabinet.id == obj_in.cabinet_id).first()
        if not cabinet:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="收纳柜位不存在"
            )

        ink_batch = db.query(InkBatch).filter(InkBatch.id == obj_in.ink_batch_id).first()
        if not ink_batch:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="墨垫批次不存在"
            )

        return super().create(db, obj_in)

    def update(
        self,
        db: Session,
        *,
        db_obj: InkPad,
        obj_in: InkPadUpdate
    ) -> InkPad:
        from datetime import datetime

        if obj_in.pad_number and obj_in.pad_number != db_obj.pad_number:
            existing = db.query(InkPad).filter(InkPad.pad_number == obj_in.pad_number).first()
            if existing:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该拓包编号已存在"
                )

        if obj_in.theme_id:
            theme = db.query(WoodTheme).filter(WoodTheme.id == obj_in.theme_id).first()
            if not theme:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="木版主题不存在"
                )

        if obj_in.cabinet_id:
            cabinet = db.query(Cabinet).filter(Cabinet.id == obj_in.cabinet_id).first()
            if not cabinet:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="收纳柜位不存在"
                )

        if obj_in.ink_batch_id:
            ink_batch = db.query(InkBatch).filter(InkBatch.id == obj_in.ink_batch_id).first()
            if not ink_batch:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="墨垫批次不存在"
                )

        old_status = db_obj.status
        new_status = obj_in.status

        result = super().update(db, db_obj=db_obj, obj_in=obj_in)

        if new_status and new_status != old_status and new_status in CANCEL_TRIGGER_STATUSES:
            reservations = db.query(Reservation).filter(
                Reservation.pad_id == db_obj.id,
                Reservation.status == "已预约待领取"
            ).all()

            now = datetime.utcnow()
            for res in reservations:
                res.status = "已取消"
                res.cancel_time = now
                res.cancel_reason = f"管理员将拓包状态修改为「{new_status}」，预约自动取消"

            if reservations:
                db.commit()
                db.refresh(result)

        return result

    def get_active_pad(self, db: Session, pad_id: int) -> Optional[InkPad]:
        return db.query(InkPad).filter(
            InkPad.id == pad_id,
            InkPad.is_active == True
        ).first()

    def get_available_pads(self, db: Session, skip: int = 0, limit: int = 100) -> List[InkPad]:
        return db.query(InkPad).filter(
            InkPad.status == "待领出",
            InkPad.is_active == True
        ).offset(skip).limit(limit).all()


wood_theme = CRUDWoodTheme(WoodTheme)
cabinet = CRUDCabinet(Cabinet)
guide = CRUDGuide(Guide)
ink_batch = CRUDInkBatch(InkBatch)
ink_pad = CRUDInkPad(InkPad)
