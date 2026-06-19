from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
from datetime import datetime

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.crud.crud_query import query
from app.crud.crud_reservation import reservation
from app.schemas.schemas import (
    QueryFilter, InkPadResponse, BorrowRecordResponse,
    StatisticsResponse, AlertResponse,
    ReservationFilter, ReservationResponse,
    ReservationStatisticsResponse, ReservationConversionRate,
    ReservationTimeoutStats, ThemeReservationHeat,
    ReservationExpiringItem, ReservationExpiredItem
)

router = APIRouter(prefix="/query", tags=["查询统计"])


@router.post("/pads", response_model=List[InkPadResponse])
def filter_pads(
    filters: QueryFilter,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.filter_pads(db, filters=filters, skip=skip, limit=limit)


@router.get("/pads", response_model=List[InkPadResponse])
def query_pads(
    theme_id: Optional[int] = None,
    cabinet_id: Optional[int] = None,
    status: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    filters = QueryFilter(
        theme_id=theme_id,
        cabinet_id=cabinet_id,
        status=status,
        start_date=start_date,
        end_date=end_date
    )
    return query.filter_pads(db, filters=filters, skip=skip, limit=limit)


@router.post("/records", response_model=List[BorrowRecordResponse])
def filter_records(
    filters: QueryFilter,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.filter_records(db, filters=filters, skip=skip, limit=limit)


@router.get("/records", response_model=List[BorrowRecordResponse])
def query_records(
    theme_id: Optional[int] = None,
    cabinet_id: Optional[int] = None,
    status: Optional[str] = None,
    guide_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    filters = QueryFilter(
        theme_id=theme_id,
        cabinet_id=cabinet_id,
        status=status,
        guide_id=guide_id,
        start_date=start_date,
        end_date=end_date
    )
    return query.filter_records(db, filters=filters, skip=skip, limit=limit)


@router.get("/statistics", response_model=StatisticsResponse)
def get_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.get_statistics(db)


@router.get("/alerts", response_model=List[AlertResponse])
def get_alerts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.get_alerts(db)


@router.get("/summary", response_model=Dict[str, Any])
def get_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.get_summary(db)


@router.get("/pad-history/{pad_id}", response_model=List[BorrowRecordResponse])
def get_pad_history(
    pad_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.get_pad_history(db, pad_id=pad_id, skip=skip, limit=limit)


@router.get("/guide-history/{guide_id}", response_model=List[BorrowRecordResponse])
def get_guide_history(
    guide_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return query.get_guide_history(db, guide_id=guide_id, skip=skip, limit=limit)


@router.post("/reservations", response_model=List[ReservationResponse])
def filter_reservations(
    filters: ReservationFilter,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    按条件筛选预约记录。

    支持的筛选维度：
    - **status**: 预约状态（已预约待领取 / 已领取 / 已取消 / 超时释放）
    - **guide_id**: 预约人（讲解员）ID
    - **theme_id**: 木版主题ID
    - **cabinet_id**: 柜位ID
    - **start_date / end_date**: 预约时间区间

    示例请求：
    ```json
    {
      "status": "已预约待领取",
      "guide_id": 1,
      "start_date": "2026-06-01T00:00:00",
      "end_date": "2026-06-30T23:59:59"
    }
    ```
    """
    return reservation.get_reservations(db, filters=filters, skip=skip, limit=limit)


@router.get("/reservations", response_model=List[ReservationResponse])
def query_reservations(
    status: Optional[str] = None,
    guide_id: Optional[int] = None,
    theme_id: Optional[int] = None,
    cabinet_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    通过查询参数筛选预约记录（GET 方式）。

    查询参数：
    - status: 预约状态
    - guide_id: 预约人ID
    - theme_id: 主题ID
    - cabinet_id: 柜位ID
    - start_date / end_date: 预约时间区间

    示例: GET /query/reservations?status=已预约待领取&guide_id=1
    """
    filters = ReservationFilter(
        status=status,
        guide_id=guide_id,
        theme_id=theme_id,
        cabinet_id=cabinet_id,
        start_date=start_date,
        end_date=end_date
    )
    return reservation.get_reservations(db, filters=filters, skip=skip, limit=limit)


@router.get("/reservation-statistics", response_model=ReservationStatisticsResponse)
def get_reservation_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取预约相关统计视图，包含三个维度：

    1. **预约转领用率**: 统计所有预约中成功转为领用的比例
       - total_reservations: 总预约数
       - picked_up: 已领取数
       - conversion_rate: 转领用率（百分比）

    2. **预约超时释放次数**: 统计因超时未领取而自动释放的预约总数

    3. **各主题预约热度**: 按主题统计预约次数，降序排列
       - theme_id: 主题ID
       - theme_name: 主题名称
       - reservation_count: 预约次数

    示例响应：
    ```json
    {
      "conversion_rate": {
        "total_reservations": 20,
        "picked_up": 15,
        "conversion_rate": 75.0
      },
      "timeout_stats": {
        "total_timeout_releases": 3
      },
      "theme_heat": [
        {"theme_id": 1, "theme_name": "书法", "reservation_count": 10},
        {"theme_id": 2, "theme_name": "山水", "reservation_count": 5}
      ]
    }
    ```
    """
    conversion_data = reservation.get_conversion_rate(db)
    timeout_data = reservation.get_timeout_stats(db)
    theme_heat_data = reservation.get_theme_heat(db)

    return ReservationStatisticsResponse(
        conversion_rate=ReservationConversionRate(**conversion_data),
        timeout_stats=ReservationTimeoutStats(**timeout_data),
        theme_heat=[ThemeReservationHeat(**t) for t in theme_heat_data]
    )


@router.get("/reservations/upcoming-expiring", response_model=List[ReservationExpiringItem])
def get_upcoming_expiring_reservations(
    within_minutes: int = Query(10, ge=1, le=1440, description="多少分钟内即将过期"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询即将过期的预约（默认 10 分钟内将过期）。

    - **within_minutes**: 时间窗口（分钟），默认 10
    - 仅返回 `已预约待领取` 且尚未到期但临近的记录
    - 响应中 `minutes_left` 表示距离过期还剩多少分钟
    """
    return reservation.get_upcoming_expiring(db, within_minutes=within_minutes)


@router.get("/reservations/expired-unpicked", response_model=List[ReservationExpiredItem])
def get_expired_unpicked_reservations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    查询已过期且未领取的预约提醒列表。

    - 包括状态为 `已预约待领取`（系统尚未识别释放）以及已被自动 `超时释放` 的预约
    - 响应中 `overdue_minutes` 表示已过期多少分钟
    - 系统在调用 `/query/reservations` 等接口时也会自动识别并释放超时预约
    """
    return reservation.get_expired_unpicked(db)
