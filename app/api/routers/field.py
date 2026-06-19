from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List

from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.crud.crud_borrow import borrow
from app.crud.crud_reservation import reservation
from app.schemas.schemas import (
    BorrowCreate, BorrowReturn, InkRefill, CleaningRecord, RecheckRecord,
    BorrowRecordResponse, BorrowRecordDetailResponse,
    ReservationCreate, ReservationResponse, ReservationPickupBorrow
)

router = APIRouter(prefix="/field", tags=["现场操作"])


@router.post("/borrow", response_model=BorrowRecordResponse, status_code=status.HTTP_201_CREATED)
def create_borrow(
    borrow_in: BorrowCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.create_borrow(db, obj_in=borrow_in)


@router.post("/return/{record_id}", response_model=BorrowRecordResponse)
def return_pad(
    record_id: int,
    return_in: BorrowReturn,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.return_pad(db, record_id=record_id, obj_in=return_in)


@router.post("/ink-refill/{record_id}", response_model=BorrowRecordResponse)
def record_ink_refill(
    record_id: int,
    refill_in: InkRefill,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.record_ink_refill(db, record_id=record_id, obj_in=refill_in)


@router.post("/ink-refill/{record_id}/finish", response_model=BorrowRecordResponse)
def finish_ink_refill(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.finish_ink_refill(db, record_id=record_id)


@router.post("/cleaning/{record_id}", response_model=BorrowRecordResponse)
def record_cleaning(
    record_id: int,
    cleaning_in: CleaningRecord,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.record_cleaning(db, record_id=record_id, obj_in=cleaning_in)


@router.post("/recheck/{record_id}", response_model=BorrowRecordResponse)
def record_recheck(
    record_id: int,
    recheck_in: RecheckRecord,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.record_recheck(db, record_id=record_id, obj_in=recheck_in)


@router.get("/active-borrows", response_model=List[BorrowRecordResponse])
def get_active_borrows(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.get_active_borrows(db, skip=skip, limit=limit)


@router.get("/records/{record_id}", response_model=BorrowRecordDetailResponse)
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    record = borrow.get_borrow_record(db, record_id=record_id)
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="领用记录不存在"
        )
    return record


@router.get("/records", response_model=List[BorrowRecordResponse])
def get_all_records(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return borrow.get_all_records(db, skip=skip, limit=limit)


@router.post("/reservations", response_model=ReservationResponse, status_code=status.HTTP_201_CREATED)
def create_reservation(
    reservation_in: ReservationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    发起拓包预约。

    现场人员可按以下方式发起预约：
    - **指定拓包**: 提供 pad_id，系统锁定该拓包
    - **按主题**: 提供 theme_id，系统自动分配该主题下可用拓包
    - **按柜位**: 提供 cabinet_id，系统自动分配该柜位下可用拓包
    - 可组合使用 theme_id 和 cabinet_id 精确筛选

    预约成功后拓包进入「已预约待领取」状态，在有效期内不可被他人领出。

    示例请求：
    ```json
    {
      "guide_id": 1,
      "theme_id": 1,
      "cabinet_id": null,
      "pad_id": null
    }
    ```

    示例响应包含预约ID、拓包信息、预约时间、到期时间等完整字段。
    """
    return reservation.create_reservation(db, obj_in=reservation_in)


@router.post("/reservations/{reservation_id}/pickup", response_model=BorrowRecordResponse)
def pickup_reservation(
    reservation_id: int,
    pickup_in: ReservationPickupBorrow,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    领取预约的拓包，直接转为正式领用。

    领取时需提供 expected_return_time（预计归还时间），系统将自动创建领用记录并关联预约。

    若预约已超时，系统会自动释放拓包并返回错误。

    示例请求：
    ```json
    {
      "expected_return_time": "2026-06-03T16:00:00"
    }
    ```

    响应即为正式领用记录（BorrowRecord），其中 reservation_id 字段标识来源预约。
    """
    return reservation.pickup_reservation(
        db, reservation_id=reservation_id,
        expected_return_time=pickup_in.expected_return_time
    )


@router.post("/reservations/{reservation_id}/cancel", response_model=ReservationResponse)
def cancel_reservation(
    reservation_id: int,
    reason: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    取消预约，释放拓包恢复可用状态。

    - 可通过 reason 参数提供取消原因
    - 取消后拓包恢复为「待领出」状态

    示例请求: POST /field/reservations/1/cancel?reason=临时有事
    """
    return reservation.cancel_reservation(db, reservation_id=reservation_id, reason=reason)


@router.get("/reservations/{reservation_id}", response_model=ReservationResponse)
def get_reservation_detail(
    reservation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取预约详情。

    包含预约的完整信息：预约人、预约拓包、预约时间、过期时间、状态等。
    查询时会自动释放已超时的预约。
    """
    res = reservation.get_reservation_detail(db, reservation_id=reservation_id)
    if not res:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="预约记录不存在"
        )
    return res


@router.get("/reservations/guide/{guide_id}", response_model=List[ReservationResponse])
def get_guide_reservations(
    guide_id: int,
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取指定讲解员的所有预约记录。

    按预约时间倒序排列，包含该讲解员的所有状态的预约。
    查询时会自动释放已超时的预约。
    """
    return reservation.get_guide_reservations(db, guide_id=guide_id, skip=skip, limit=limit)
