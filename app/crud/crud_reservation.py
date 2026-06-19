from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import HTTPException, status
from sqlalchemy import and_, func, select

from app.models.models import Reservation, InkPad, Guide, WoodTheme, Cabinet, BorrowRecord
from app.schemas.schemas import (
    ReservationCreate, ReservationConfigUpdate, ReservationFilter,
    CANCEL_TRIGGER_STATUSES
)
from app.core.config import settings


class CRUDReservation:
    def _validate_guide(self, db: Session, guide_id: int) -> Guide:
        guide = db.query(Guide).filter(Guide.id == guide_id).first()
        if not guide:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="讲解员不存在"
            )
        return guide

    def _find_available_pad(
        self,
        db: Session,
        theme_id: Optional[int],
        cabinet_id: Optional[int],
        pad_id: Optional[int]
    ) -> InkPad:
        if pad_id:
            pad = db.query(InkPad).filter(
                InkPad.id == pad_id,
                InkPad.is_active == True
            ).first()
            if not pad:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="拓包不存在或已停用"
                )
            if not pad.reservation_enabled:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该拓包未开启预约功能"
                )
            if pad.status != "待领出":
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"拓包当前状态为「{pad.status}」，不可预约"
                )
            existing_reservation = db.query(Reservation).filter(
                Reservation.pad_id == pad_id,
                Reservation.status == "已预约待领取"
            ).first()
            if existing_reservation:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="该拓包已有待领取的预约"
                )
            return pad

        query = db.query(InkPad).filter(
            InkPad.status == "待领出",
            InkPad.is_active == True,
            InkPad.reservation_enabled == True
        )

        if theme_id:
            query = query.filter(InkPad.theme_id == theme_id)
        if cabinet_id:
            query = query.filter(InkPad.cabinet_id == cabinet_id)

        reserved_pad_ids = select(Reservation.pad_id).where(
            Reservation.status == "已预约待领取",
            Reservation.pad_id.isnot(None)
        )

        query = query.filter(~InkPad.id.in_(reserved_pad_ids))

        pad = query.first()
        if not pad:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="没有符合条件的可用拓包"
            )
        return pad

    def create_reservation(self, db: Session, obj_in: ReservationCreate) -> Reservation:
        self.release_expired_reservations(db)

        if not obj_in.pad_id and not obj_in.theme_id and not obj_in.cabinet_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="必须指定拓包ID、木版主题或柜位中的至少一项"
            )

        guide = self._validate_guide(db, obj_in.guide_id)
        pad = self._find_available_pad(db, obj_in.theme_id, obj_in.cabinet_id, obj_in.pad_id)

        max_minutes = pad.max_reserve_minutes or settings.DEFAULT_MAX_RESERVE_MINUTES
        now = datetime.utcnow()
        expire_time = now + timedelta(minutes=max_minutes)

        reservation = Reservation(
            pad_id=pad.id,
            guide_id=obj_in.guide_id,
            theme_id=obj_in.theme_id or pad.theme_id,
            cabinet_id=obj_in.cabinet_id or pad.cabinet_id,
            status="已预约待领取",
            reserve_time=now,
            expire_time=expire_time
        )

        pad.status = "已预约待领取"

        db.add(reservation)
        db.commit()
        db.refresh(reservation)
        db.refresh(pad)
        return reservation

    def pickup_reservation(
        self,
        db: Session,
        reservation_id: int,
        expected_return_time: datetime
    ) -> BorrowRecord:
        self.release_expired_reservations(db)

        reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
        if not reservation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="预约记录不存在"
            )

        if reservation.status != "已预约待领取":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"预约当前状态为「{reservation.status}」，不可领取"
            )

        now = datetime.utcnow()

        pad = db.query(InkPad).filter(InkPad.id == reservation.pad_id).first()
        if not pad or pad.status != "已预约待领取":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="拓包状态异常，无法领取"
            )

        if expected_return_time <= now:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="预计归还时间必须晚于当前时间"
            )

        reservation.status = "已领取"
        reservation.pickup_time = now

        pad.status = "使用中"

        borrow_record = BorrowRecord(
            pad_id=pad.id,
            guide_id=reservation.guide_id,
            borrow_time=now,
            expected_return_time=expected_return_time,
            borrow_status="使用中",
            reservation_id=reservation.id
        )

        db.add(borrow_record)
        db.commit()
        db.refresh(reservation)
        db.refresh(pad)
        db.refresh(borrow_record)
        return borrow_record

    def cancel_reservation(self, db: Session, reservation_id: int, reason: Optional[str] = None) -> Reservation:
        self.release_expired_reservations(db)

        reservation = db.query(Reservation).filter(Reservation.id == reservation_id).first()
        if not reservation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="预约记录不存在"
            )

        if reservation.status != "已预约待领取":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"预约当前状态为「{reservation.status}」，不可取消"
            )

        reservation.status = "已取消"
        reservation.cancel_time = datetime.utcnow()
        reservation.cancel_reason = reason or "手动取消预约"

        if reservation.pad_id:
            pad = db.query(InkPad).filter(InkPad.id == reservation.pad_id).first()
            if pad and pad.status == "已预约待领取":
                pad.status = "待领出"

        db.commit()
        db.refresh(reservation)
        return reservation

    def release_expired_reservations(self, db: Session) -> List[Reservation]:
        now = datetime.utcnow()
        expired = db.query(Reservation).filter(
            Reservation.status == "已预约待领取",
            Reservation.expire_time < now
        ).all()

        for reservation in expired:
            reservation.status = "超时释放"
            reservation.cancel_time = now
            reservation.cancel_reason = "预约超时未领取，自动释放"

            if reservation.pad_id:
                pad = db.query(InkPad).filter(InkPad.id == reservation.pad_id).first()
                if pad and pad.status == "已预约待领取":
                    pad.status = "待领出"

        db.commit()
        return expired

    def check_pad_status_conflict(self, db: Session, pad_id: int, new_status: str) -> List[Reservation]:
        if new_status not in CANCEL_TRIGGER_STATUSES:
            return []

        reservations = db.query(Reservation).filter(
            Reservation.pad_id == pad_id,
            Reservation.status == "已预约待领取"
        ).all()

        now = datetime.utcnow()
        for reservation in reservations:
            reservation.status = "已取消"
            reservation.cancel_time = now
            reservation.cancel_reason = f"拓包进入「{new_status}」状态，预约自动取消"

        if reservations:
            db.commit()

        return reservations

    def get_reservation(self, db: Session, reservation_id: int) -> Optional[Reservation]:
        self.release_expired_reservations(db)
        return db.query(Reservation).filter(Reservation.id == reservation_id).first()

    def get_reservations(
        self,
        db: Session,
        filters: ReservationFilter,
        skip: int = 0,
        limit: int = 100
    ) -> List[Reservation]:
        self.release_expired_reservations(db)

        query = db.query(Reservation)

        if filters.status:
            query = query.filter(Reservation.status == filters.status)
        if filters.guide_id:
            query = query.filter(Reservation.guide_id == filters.guide_id)
        if filters.theme_id:
            query = query.filter(Reservation.theme_id == filters.theme_id)
        if filters.cabinet_id:
            query = query.filter(Reservation.cabinet_id == filters.cabinet_id)
        if filters.start_date:
            query = query.filter(Reservation.reserve_time >= filters.start_date)
        if filters.end_date:
            query = query.filter(Reservation.reserve_time <= filters.end_date)

        return query.order_by(Reservation.reserve_time.desc()).offset(skip).limit(limit).all()

    def update_pad_reservation_config(
        self,
        db: Session,
        pad_id: int,
        config_in: ReservationConfigUpdate
    ) -> InkPad:
        pad = db.query(InkPad).filter(InkPad.id == pad_id).first()
        if not pad:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="拓包不存在"
            )

        if config_in.reservation_enabled is not None:
            pad.reservation_enabled = config_in.reservation_enabled
        if config_in.max_reserve_minutes is not None:
            pad.max_reserve_minutes = config_in.max_reserve_minutes

        db.commit()
        db.refresh(pad)
        return pad

    def get_conversion_rate(self, db: Session) -> dict:
        self.release_expired_reservations(db)
        total = db.query(Reservation).count()
        if total == 0:
            return {
                "total_reservations": 0,
                "picked_up": 0,
                "conversion_rate": 0.0
            }

        picked_up = db.query(Reservation).filter(
            Reservation.status == "已领取"
        ).count()

        return {
            "total_reservations": total,
            "picked_up": picked_up,
            "conversion_rate": round(picked_up / total * 100, 2)
        }

    def get_timeout_stats(self, db: Session) -> dict:
        self.release_expired_reservations(db)
        total_timeout = db.query(Reservation).filter(
            Reservation.status == "超时释放"
        ).count()

        return {
            "total_timeout_releases": total_timeout
        }

    def get_theme_heat(self, db: Session) -> List[dict]:
        self.release_expired_reservations(db)
        results = db.query(
            WoodTheme.id,
            WoodTheme.name,
            func.count(Reservation.id).label("reservation_count")
        ).join(
            Reservation, Reservation.theme_id == WoodTheme.id
        ).group_by(
            WoodTheme.id, WoodTheme.name
        ).order_by(
            func.count(Reservation.id).desc()
        ).all()

        return [
            {
                "theme_id": r[0],
                "theme_name": r[1],
                "reservation_count": r[2]
            }
            for r in results
        ]

    def get_expiring_soon(
        self,
        db: Session,
        within_minutes: int = 15
    ) -> List[Reservation]:
        self.release_expired_reservations(db)
        now = datetime.utcnow()
        threshold = now + timedelta(minutes=within_minutes)
        return db.query(Reservation).filter(
            Reservation.status == "已预约待领取",
            Reservation.expire_time >= now,
            Reservation.expire_time <= threshold
        ).order_by(Reservation.expire_time.asc()).all()

    def get_expired_unclaimed(self, db: Session) -> List[Reservation]:
        self.release_expired_reservations(db)
        now = datetime.utcnow()
        return db.query(Reservation).filter(
            Reservation.status == "超时释放"
        ).order_by(Reservation.cancel_time.desc()).limit(50).all()

    def get_guide_reservations(
        self,
        db: Session,
        guide_id: int,
        skip: int = 0,
        limit: int = 50
    ) -> List[Reservation]:
        self.release_expired_reservations(db)
        return db.query(Reservation).filter(
            Reservation.guide_id == guide_id
        ).order_by(Reservation.reserve_time.desc()).offset(skip).limit(limit).all()

    def get_active_reservation_by_pad_and_guide(
        self,
        db: Session,
        pad_id: int,
        guide_id: int
    ) -> Optional[Reservation]:
        self.release_expired_reservations(db)
        return db.query(Reservation).filter(
            Reservation.pad_id == pad_id,
            Reservation.guide_id == guide_id,
            Reservation.status == "已预约待领取"
        ).first()

    def get_reservation_statistics_extended(self, db: Session) -> dict:
        self.release_expired_reservations(db)
        now = datetime.utcnow()
        total = db.query(Reservation).count()
        active = db.query(Reservation).filter(
            Reservation.status == "已预约待领取"
        ).count()
        picked_up = db.query(Reservation).filter(
            Reservation.status == "已领取"
        ).count()
        cancelled = db.query(Reservation).filter(
            Reservation.status == "已取消"
        ).count()
        timeout = db.query(Reservation).filter(
            Reservation.status == "超时释放"
        ).count()
        expiring_soon = db.query(Reservation).filter(
            Reservation.status == "已预约待领取",
            Reservation.expire_time >= now,
            Reservation.expire_time <= now + timedelta(minutes=15)
        ).count()

        return {
            "total_reservations": total,
            "active_reservations": active,
            "picked_up": picked_up,
            "cancelled": cancelled,
            "timeout_releases": timeout,
            "expiring_soon": expiring_soon
        }

    def batch_update_reservation_config(
        self,
        db: Session,
        config_in: "ReservationConfigUpdate",
        theme_id: Optional[int] = None,
        cabinet_id: Optional[int] = None
    ) -> dict:
        query = db.query(InkPad).filter(InkPad.is_active == True)
        if theme_id:
            query = query.filter(InkPad.theme_id == theme_id)
        if cabinet_id:
            query = query.filter(InkPad.cabinet_id == cabinet_id)

        pads = query.all()
        updated_count = 0

        for pad in pads:
            updated = False
            if config_in.reservation_enabled is not None and pad.reservation_enabled != config_in.reservation_enabled:
                pad.reservation_enabled = config_in.reservation_enabled
                updated = True
            if config_in.max_reserve_minutes is not None and pad.max_reserve_minutes != config_in.max_reserve_minutes:
                pad.max_reserve_minutes = config_in.max_reserve_minutes
                updated = True
            if updated:
                updated_count += 1

        db.commit()
        return {
            "updated_count": updated_count,
            "total_matching": len(pads)
        }

    def get_reservation_config_summary(self, db: Session) -> dict:
        total_pads = db.query(InkPad).filter(InkPad.is_active == True).count()
        reservation_enabled_count = db.query(InkPad).filter(
            InkPad.is_active == True,
            InkPad.reservation_enabled == True
        ).count()

        from sqlalchemy import func
        max_minutes_result = db.query(
            func.min(InkPad.max_reserve_minutes),
            func.max(InkPad.max_reserve_minutes),
            func.avg(InkPad.max_reserve_minutes)
        ).filter(InkPad.is_active == True).first()

        return {
            "total_pads": total_pads,
            "reservation_enabled_count": reservation_enabled_count,
            "reservation_disabled_count": total_pads - reservation_enabled_count,
            "min_reserve_minutes": max_minutes_result[0] or 0,
            "max_reserve_minutes": max_minutes_result[1] or 0,
            "avg_reserve_minutes": round(max_minutes_result[2] or 0, 1)
        }


reservation = CRUDReservation()
