from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy import and_, or_, func

from app.models.models import BorrowRecord, InkPad, Guide, WoodTheme, Cabinet, Reservation
from app.schemas.schemas import (
    BorrowCreate, BorrowReturn, InkRefill, CleaningRecord, RecheckRecord,
    CANCEL_TRIGGER_STATUSES
)
from app.core.config import settings


class CRUDBorrow:
    def _cancel_pending_reservations(self, db: Session, pad_id: int, new_status: str):
        if new_status not in CANCEL_TRIGGER_STATUSES:
            return

        reservations = db.query(Reservation).filter(
            Reservation.pad_id == pad_id,
            Reservation.status == "已预约待领取"
        ).all()

        now = datetime.utcnow()
        for r in reservations:
            r.status = "已取消"
            r.cancel_time = now
            r.cancel_reason = f"拓包进入「{new_status}」状态，预约自动取消"

        if reservations:
            db.flush()

    def check_pad_borrowable(self, db: Session, pad_id: int) -> Tuple[bool, Optional[str]]:
        from app.crud.crud_reservation import reservation as reservation_crud
        reservation_crud.release_expired_reservations(db)

        pad = db.query(InkPad).filter(
            InkPad.id == pad_id,
            InkPad.is_active == True
        ).first()

        if not pad:
            return False, "拓包不存在或已停用"

        if pad.status == "已预约待领取":
            return False, "该拓包已被预约，不可直接领出"

        if pad.status != "待领出":
            return False, f"拓包当前状态为「{pad.status}」，不可领用"

        active_borrow = db.query(BorrowRecord).filter(
            BorrowRecord.pad_id == pad_id,
            BorrowRecord.borrow_status.in_(["使用中", "待清洁", "待复查", "补墨中"])
        ).first()

        if active_borrow:
            return False, "该拓包已有未完成的领用记录，不可重复分配"

        return True, None

    def check_guide_exists(self, db: Session, guide_id: int) -> Optional[Guide]:
        return db.query(Guide).filter(Guide.id == guide_id).first()

    def check_overdue(self, db: Session, record: BorrowRecord) -> BorrowRecord:
        if record.actual_return_time is None:
            now = datetime.utcnow()
            if now > record.expected_return_time:
                record.is_overdue = True
                db.commit()
                db.refresh(record)
        return record

    def create_borrow(self, db: Session, obj_in: BorrowCreate) -> BorrowRecord:
        can_borrow, error_msg = self.check_pad_borrowable(db, obj_in.pad_id)
        if not can_borrow:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_msg
            )

        guide = self.check_guide_exists(db, obj_in.guide_id)
        if not guide:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="讲解员不存在"
            )

        if obj_in.expected_return_time <= datetime.utcnow():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="预计归还时间必须晚于当前时间"
            )

        borrow_data = obj_in.model_dump()
        db_borrow = BorrowRecord(**borrow_data)
        db.add(db_borrow)

        pad = db.query(InkPad).filter(InkPad.id == obj_in.pad_id).first()
        pad.status = "使用中"

        db.commit()
        db.refresh(db_borrow)
        db.refresh(pad)
        return db_borrow

    def return_pad(self, db: Session, record_id: int, obj_in: BorrowReturn) -> BorrowRecord:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="领用记录不存在"
            )

        if record.borrow_status not in ["使用中", "补墨中"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"当前领用状态为「{record.borrow_status}」，不可归还"
            )

        record.actual_return_time = obj_in.actual_return_time or datetime.utcnow()
        record.borrow_status = "待清洁"
        record.damage_note = obj_in.damage_note

        if record.actual_return_time > record.expected_return_time:
            record.is_overdue = True

        pad = db.query(InkPad).filter(InkPad.id == record.pad_id).first()
        pad.status = "待清洁"
        self._cancel_pending_reservations(db, record.pad_id, "待清洁")

        if obj_in.damage_note:
            pad.loss_count += 1

        db.commit()
        db.refresh(record)
        db.refresh(pad)
        return record

    def record_ink_refill(self, db: Session, record_id: int, obj_in: InkRefill) -> BorrowRecord:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="领用记录不存在"
            )

        if record.borrow_status not in ["使用中"]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"当前领用状态为「{record.borrow_status}」，不可补墨"
            )

        record.ink_refill_time = datetime.utcnow()
        record.ink_refill_note = obj_in.note
        record.borrow_status = "补墨中"

        pad = db.query(InkPad).filter(InkPad.id == record.pad_id).first()
        pad.status = "补墨中"
        self._cancel_pending_reservations(db, record.pad_id, "补墨中")

        db.commit()
        db.refresh(record)
        db.refresh(pad)
        return record

    def finish_ink_refill(self, db: Session, record_id: int) -> BorrowRecord:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="领用记录不存在"
            )

        if record.borrow_status != "补墨中":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"当前领用状态为「{record.borrow_status}」，不可完成补墨"
            )

        record.borrow_status = "待复查"
        record.ink_refill_finish_time = datetime.utcnow()

        pad = db.query(InkPad).filter(InkPad.id == record.pad_id).first()
        pad.status = "待复查"

        db.commit()
        db.refresh(record)
        db.refresh(pad)
        return record

    def record_cleaning(self, db: Session, record_id: int, obj_in: CleaningRecord) -> BorrowRecord:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="领用记录不存在"
            )

        if record.borrow_status != "待清洁":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"当前领用状态为「{record.borrow_status}」，不可清洁"
            )

        record.cleaning_time = datetime.utcnow()
        record.cleaning_note = obj_in.note
        record.borrow_status = "待复查"

        pad = db.query(InkPad).filter(InkPad.id == record.pad_id).first()
        pad.status = "待复查"

        db.commit()
        db.refresh(record)
        db.refresh(pad)
        return record

    def record_recheck(self, db: Session, record_id: int, obj_in: RecheckRecord) -> BorrowRecord:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if not record:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="领用记录不存在"
            )

        if record.borrow_status != "待复查":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"当前领用状态为「{record.borrow_status}」，不可复查"
            )

        record.recheck_time = datetime.utcnow()
        record.recheck_result = obj_in.recheck_result
        record.recheck_note = obj_in.recheck_note

        pad = db.query(InkPad).filter(InkPad.id == record.pad_id).first()

        if obj_in.recheck_result == "合格":
            record.borrow_status = "已归还"
            pad.status = "待领出"
        elif obj_in.recheck_result == "不合格":
            record.borrow_status = "已归还"
            pad.status = "停用留置"
            pad.loss_count += 1
            self._cancel_pending_reservations(db, record.pad_id, "停用留置")
        elif obj_in.recheck_result == "需维修":
            record.borrow_status = "已归还"
            pad.status = "停用留置"
            self._cancel_pending_reservations(db, record.pad_id, "停用留置")

        db.commit()
        db.refresh(record)
        db.refresh(pad)
        return record

    def get_active_borrows(self, db: Session, skip: int = 0, limit: int = 100) -> List[BorrowRecord]:
        records = db.query(BorrowRecord).filter(
            BorrowRecord.borrow_status.in_(["使用中", "待清洁", "待复查", "补墨中"])
        ).offset(skip).limit(limit).all()

        for record in records:
            self.check_overdue(db, record)

        return records

    def get_overdue_borrows(self, db: Session) -> List[BorrowRecord]:
        now = datetime.utcnow()

        unreturned_overdue = db.query(BorrowRecord).filter(
            BorrowRecord.actual_return_time.is_(None),
            BorrowRecord.expected_return_time < now,
            BorrowRecord.borrow_status.in_(["使用中", "补墨中", "待清洁", "待复查"])
        ).all()

        for record in unreturned_overdue:
            record.is_overdue = True
        db.commit()

        return unreturned_overdue

    def get_unrechecked_after_ink(self, db: Session) -> List[BorrowRecord]:
        now = datetime.utcnow()
        recheck_threshold = now - timedelta(hours=settings.INK_RECHECK_HOURS)

        return db.query(BorrowRecord).filter(
            BorrowRecord.ink_refill_finish_time.isnot(None),
            BorrowRecord.recheck_time.is_(None),
            BorrowRecord.ink_refill_finish_time < recheck_threshold,
            BorrowRecord.borrow_status.in_(["待复查"])
        ).all()

    def detect_high_loss_themes(self, db: Session) -> List[Tuple[int, str, int, int]]:
        results = db.query(
            WoodTheme.id,
            WoodTheme.name,
            func.sum(InkPad.loss_count).label("total_loss"),
            func.count(InkPad.id).label("pad_count")
        ).join(InkPad, InkPad.theme_id == WoodTheme.id).group_by(
            WoodTheme.id, WoodTheme.name
        ).having(
            func.sum(InkPad.loss_count) >= settings.HIGH_LOSS_THRESHOLD
        ).order_by(
            func.sum(InkPad.loss_count).desc()
        ).all()

        return results

    def detect_cabinet_conflicts(self, db: Session) -> List[Tuple[int, int, str, str]]:
        subquery = db.query(
            InkPad.cabinet_id,
            func.count(InkPad.id).label("pad_count")
        ).filter(
            InkPad.status == "待领出",
            InkPad.is_active == True
        ).group_by(InkPad.cabinet_id).having(
            func.count(InkPad.id) > 1
        ).subquery()

        conflicts = db.query(
            Cabinet.id,
            Cabinet.location,
            InkPad.pad_number,
            InkPad.status
        ).join(
            subquery, InkPad.cabinet_id == subquery.c.cabinet_id
        ).join(
            Cabinet, Cabinet.id == InkPad.cabinet_id
        ).filter(
            InkPad.status == "待领出",
            InkPad.is_active == True
        ).order_by(
            Cabinet.location, InkPad.pad_number
        ).all()

        return conflicts

    def get_borrow_record(self, db: Session, record_id: int) -> Optional[BorrowRecord]:
        record = db.query(BorrowRecord).filter(BorrowRecord.id == record_id).first()
        if record:
            self.check_overdue(db, record)
        return record

    def get_all_records(self, db: Session, skip: int = 0, limit: int = 100) -> List[BorrowRecord]:
        records = db.query(BorrowRecord).order_by(
            BorrowRecord.borrow_time.desc()
        ).offset(skip).limit(limit).all()

        for record in records:
            self.check_overdue(db, record)

        return records


borrow = CRUDBorrow()
