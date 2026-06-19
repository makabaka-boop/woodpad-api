from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Dict, Any
from sqlalchemy import and_, func, case

from app.models.models import BorrowRecord, InkPad, WoodTheme, Cabinet, Guide, InkBatch, Reservation
from app.schemas.schemas import (
    QueryFilter, StatisticsResponse, HighLossTheme,
    PendingCleanItem, DurationDistribution, AlertResponse,
    ExpiringReservationItem
)
from app.core.config import settings
from app.crud.crud_borrow import borrow
from app.crud.crud_reservation import reservation


class CRUDQuery:
    def filter_pads(self, db: Session, filters: QueryFilter, skip: int = 0, limit: int = 100) -> List[InkPad]:
        query = db.query(InkPad).filter(InkPad.is_active == True)

        if filters.theme_id:
            query = query.filter(InkPad.theme_id == filters.theme_id)
        if filters.cabinet_id:
            query = query.filter(InkPad.cabinet_id == filters.cabinet_id)
        if filters.status:
            query = query.filter(InkPad.status == filters.status)

        if filters.start_date:
            query = query.filter(InkPad.created_at >= filters.start_date)
        if filters.end_date:
            query = query.filter(InkPad.created_at <= filters.end_date)

        return query.order_by(InkPad.updated_at.desc()).offset(skip).limit(limit).all()

    def filter_records(self, db: Session, filters: QueryFilter, skip: int = 0, limit: int = 100) -> List[BorrowRecord]:
        query = db.query(BorrowRecord)

        need_join_pad = filters.theme_id or filters.cabinet_id
        if need_join_pad:
            query = query.join(InkPad, BorrowRecord.pad_id == InkPad.id)
            if filters.theme_id:
                query = query.filter(InkPad.theme_id == filters.theme_id)
            if filters.cabinet_id:
                query = query.filter(InkPad.cabinet_id == filters.cabinet_id)
        if filters.status:
            query = query.filter(BorrowRecord.borrow_status == filters.status)
        if filters.guide_id:
            query = query.filter(BorrowRecord.guide_id == filters.guide_id)

        if filters.start_date:
            query = query.filter(BorrowRecord.borrow_time >= filters.start_date)
        if filters.end_date:
            query = query.filter(BorrowRecord.borrow_time <= filters.end_date)

        records = query.order_by(BorrowRecord.borrow_time.desc()).offset(skip).limit(limit).all()

        for record in records:
            borrow.check_overdue(db, record)

        return records

    def get_high_loss_themes(self, db: Session) -> List[HighLossTheme]:
        results = borrow.detect_high_loss_themes(db)
        return [
            HighLossTheme(
                theme_id=r[0],
                theme_name=r[1],
                loss_count=r[2],
                pad_count=r[3]
            )
            for r in results
        ]

    def get_pending_clean_list(self, db: Session) -> List[PendingCleanItem]:
        now = datetime.utcnow()
        pending_records = db.query(BorrowRecord).filter(
            BorrowRecord.borrow_status == "待清洁"
        ).order_by(BorrowRecord.actual_return_time.asc()).all()

        items = []
        for record in pending_records:
            return_time = record.actual_return_time or record.borrow_time
            overdue_hours = (now - return_time).total_seconds() / 3600

            theme_name = record.pad.theme.name if record.pad and record.pad.theme else ""
            guide_name = record.guide.name if record.guide else ""
            pad_number = record.pad.pad_number if record.pad else ""

            items.append(PendingCleanItem(
                record_id=record.id,
                pad_id=record.pad_id,
                pad_number=pad_number,
                theme_name=theme_name,
                guide_name=guide_name,
                return_time=return_time,
                overdue_hours=round(overdue_hours, 2)
            ))

        return items

    def get_duration_distribution(self, db: Session) -> List[DurationDistribution]:
        completed_records = db.query(BorrowRecord).filter(
            BorrowRecord.actual_return_time.isnot(None)
        ).all()

        ranges = {
            "0-1小时": 0,
            "1-2小时": 0,
            "2-4小时": 0,
            "4-8小时": 0,
            "8小时以上": 0
        }

        for record in completed_records:
            if record.actual_return_time and record.borrow_time:
                duration = (record.actual_return_time - record.borrow_time).total_seconds() / 3600
                if duration <= 1:
                    ranges["0-1小时"] += 1
                elif duration <= 2:
                    ranges["1-2小时"] += 1
                elif duration <= 4:
                    ranges["2-4小时"] += 1
                elif duration <= 8:
                    ranges["4-8小时"] += 1
                else:
                    ranges["8小时以上"] += 1

        return [
            DurationDistribution(range=k, count=v)
            for k, v in ranges.items()
        ]

    def get_statistics(self, db: Session) -> StatisticsResponse:
        return StatisticsResponse(
            high_loss_themes=self.get_high_loss_themes(db),
            pending_clean_list=self.get_pending_clean_list(db),
            duration_distribution=self.get_duration_distribution(db)
        )

    def get_expiring_reservations(
        self,
        db: Session,
        within_minutes: int = 15
    ) -> List[ExpiringReservationItem]:
        expiring = reservation.get_expiring_soon(db, within_minutes=within_minutes)
        now = datetime.utcnow()
        items = []
        for r in expiring:
            minutes_remaining = max(0, int((r.expire_time - now).total_seconds() / 60))
            pad_number = r.pad.pad_number if r.pad else ""
            guide_name = r.guide.name if r.guide else ""
            theme_name = r.theme.name if r.theme else ""
            items.append(ExpiringReservationItem(
                reservation_id=r.id,
                pad_id=r.pad_id,
                pad_number=pad_number,
                guide_id=r.guide_id,
                guide_name=guide_name,
                theme_name=theme_name,
                reserve_time=r.reserve_time,
                expire_time=r.expire_time,
                minutes_remaining=minutes_remaining
            ))
        return items

    def get_alerts(self, db: Session) -> List[AlertResponse]:
        alerts = []

        high_loss_themes = self.get_high_loss_themes(db)
        for theme in high_loss_themes:
            alerts.append(AlertResponse(
                alert_type="高损耗主题",
                message=f"主题「{theme.theme_name}」损耗次数达{theme.loss_count}次，已超过阈值{settings.HIGH_LOSS_THRESHOLD}次",
                details={
                    "theme_id": theme.theme_id,
                    "theme_name": theme.theme_name,
                    "loss_count": theme.loss_count,
                    "pad_count": theme.pad_count,
                    "threshold": settings.HIGH_LOSS_THRESHOLD
                },
                level="warning"
            ))

        overdue_records = borrow.get_overdue_borrows(db)
        for record in overdue_records:
            overdue_hours = (datetime.utcnow() - record.expected_return_time).total_seconds() / 3600
            pad_number = record.pad.pad_number if record.pad else ""
            guide_name = record.guide.name if record.guide else ""
            alerts.append(AlertResponse(
                alert_type="归还超时",
                message=f"拓包「{pad_number}」已超时{round(overdue_hours, 1)}小时未归还，责任人：{guide_name}",
                details={
                    "record_id": record.id,
                    "pad_id": record.pad_id,
                    "pad_number": pad_number,
                    "guide_id": record.guide_id,
                    "guide_name": guide_name,
                    "expected_return_time": record.expected_return_time.isoformat(),
                    "overdue_hours": round(overdue_hours, 2)
                },
                level="error"
            ))

        unrechecked_records = borrow.get_unrechecked_after_ink(db)
        for record in unrechecked_records:
            unrechecked_hours = (datetime.utcnow() - record.ink_refill_finish_time).total_seconds() / 3600 if record.ink_refill_finish_time else 0
            pad_number = record.pad.pad_number if record.pad else ""
            alerts.append(AlertResponse(
                alert_type="补墨未复查",
                message=f"拓包「{pad_number}」补墨后已{round(unrechecked_hours, 1)}小时未复查",
                details={
                    "record_id": record.id,
                    "pad_id": record.pad_id,
                    "pad_number": pad_number,
                    "ink_refill_finish_time": record.ink_refill_finish_time.isoformat() if record.ink_refill_finish_time else None,
                    "unrechecked_hours": round(unrechecked_hours, 2)
                },
                level="warning"
            ))

        cabinet_conflicts = borrow.detect_cabinet_conflicts(db)
        conflict_dict: Dict[str, List[Dict[str, Any]]] = {}
        for conflict in cabinet_conflicts:
            cabinet_id, location, pad_number, status = conflict
            if location not in conflict_dict:
                conflict_dict[location] = []
            conflict_dict[location].append({
                "cabinet_id": cabinet_id,
                "pad_number": pad_number,
                "status": status
            })

        for location, pads in conflict_dict.items():
            alerts.append(AlertResponse(
                alert_type="柜位冲突",
                message=f"柜位「{location}」存放了{len(pads)}个待领出拓包，存在冲突风险",
                details={
                    "cabinet_location": location,
                    "cabinet_id": pads[0]["cabinet_id"] if pads else None,
                    "pads_in_conflict": pads
                },
                level="warning"
            ))

        expiring_items = self.get_expiring_reservations(db, within_minutes=15)
        for item in expiring_items:
            alerts.append(AlertResponse(
                alert_type="预约即将过期",
                message=f"拓包「{item.pad_number}」预约将在{item.minutes_remaining}分钟后过期，预约人：{item.guide_name}",
                details={
                    "reservation_id": item.reservation_id,
                    "pad_id": item.pad_id,
                    "pad_number": item.pad_number,
                    "guide_id": item.guide_id,
                    "guide_name": item.guide_name,
                    "theme_name": item.theme_name,
                    "expire_time": item.expire_time.isoformat(),
                    "minutes_remaining": item.minutes_remaining
                },
                level="warning" if item.minutes_remaining > 5 else "error"
            ))

        just_expired = reservation.get_expired_unclaimed(db)
        now = datetime.utcnow()
        for r in just_expired[:10]:
            if r.cancel_time and (now - r.cancel_time).total_seconds() < 3600:
                pad_number = r.pad.pad_number if r.pad else ""
                guide_name = r.guide.name if r.guide else ""
                alerts.append(AlertResponse(
                    alert_type="预约超时释放",
                    message=f"拓包「{pad_number}」预约已超时自动释放，原预约人：{guide_name}",
                    details={
                        "reservation_id": r.id,
                        "pad_id": r.pad_id,
                        "pad_number": pad_number,
                        "guide_id": r.guide_id,
                        "guide_name": guide_name,
                        "cancel_time": r.cancel_time.isoformat() if r.cancel_time else None
                    },
                    level="info"
                ))

        return alerts

    def get_pad_history(self, db: Session, pad_id: int, skip: int = 0, limit: int = 50) -> List[BorrowRecord]:
        records = db.query(BorrowRecord).filter(
            BorrowRecord.pad_id == pad_id
        ).order_by(BorrowRecord.borrow_time.desc()).offset(skip).limit(limit).all()

        for record in records:
            borrow.check_overdue(db, record)

        return records

    def get_guide_history(self, db: Session, guide_id: int, skip: int = 0, limit: int = 50) -> List[BorrowRecord]:
        records = db.query(BorrowRecord).filter(
            BorrowRecord.guide_id == guide_id
        ).order_by(BorrowRecord.borrow_time.desc()).offset(skip).limit(limit).all()

        for record in records:
            borrow.check_overdue(db, record)

        return records

    def get_summary(self, db: Session) -> Dict[str, Any]:
        reservation.release_expired_reservations(db)

        total_pads = db.query(InkPad).filter(InkPad.is_active == True).count()
        available_pads = db.query(InkPad).filter(
            InkPad.status == "待领出",
            InkPad.is_active == True
        ).count()
        reserved_pads = db.query(InkPad).filter(
            InkPad.status == "已预约待领取",
            InkPad.is_active == True
        ).count()
        in_use_pads = db.query(InkPad).filter(
            InkPad.status == "使用中",
            InkPad.is_active == True
        ).count()
        suspended_pads = db.query(InkPad).filter(
            InkPad.status == "停用留置",
            InkPad.is_active == True
        ).count()

        total_records = db.query(BorrowRecord).count()
        active_records = db.query(BorrowRecord).filter(
            BorrowRecord.borrow_status.in_(["使用中", "待清洁", "待复查", "补墨中"])
        ).count()

        today = datetime.utcnow().date()
        today_borrows = db.query(BorrowRecord).filter(
            func.date(BorrowRecord.borrow_time) == today
        ).count()
        today_returns = db.query(BorrowRecord).filter(
            func.date(BorrowRecord.actual_return_time) == today
        ).count()

        total_loss = db.query(func.sum(InkPad.loss_count)).scalar() or 0

        reservation_stats = reservation.get_reservation_statistics_extended(db)

        return {
            "total_pads": total_pads,
            "available_pads": available_pads,
            "reserved_pads": reserved_pads,
            "in_use_pads": in_use_pads,
            "suspended_pads": suspended_pads,
            "total_records": total_records,
            "active_records": active_records,
            "today_borrows": today_borrows,
            "today_returns": today_returns,
            "total_loss_count": total_loss,
            "alert_count": len(self.get_alerts(db)),
            "reservation_stats": reservation_stats
        }


query = CRUDQuery()
