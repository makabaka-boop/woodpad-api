from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List, Optional

from app.core.database import get_db
from app.core.security import get_current_active_user
from app.models.models import User
from app.crud.crud_admin import wood_theme, cabinet, guide, ink_batch, ink_pad
from app.crud.crud_reservation import reservation
from app.schemas.schemas import (
    WoodThemeCreate, WoodThemeUpdate, WoodThemeResponse,
    CabinetCreate, CabinetUpdate, CabinetResponse,
    GuideCreate, GuideUpdate, GuideResponse,
    InkBatchCreate, InkBatchUpdate, InkBatchResponse,
    InkPadCreate, InkPadUpdate, InkPadResponse,
    ReservationConfigUpdate, BatchConfigResponse, ReservationConfigSummary
)

router = APIRouter(prefix="/admin", tags=["管理员维护"])


@router.post("/themes", response_model=WoodThemeResponse, status_code=status.HTTP_201_CREATED)
def create_theme(
    theme_in: WoodThemeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return wood_theme.create(db, obj_in=theme_in)


@router.get("/themes", response_model=List[WoodThemeResponse])
def get_themes(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return wood_theme.get_multi(db, skip=skip, limit=limit)


@router.get("/themes/{theme_id}", response_model=WoodThemeResponse)
def get_theme(
    theme_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    theme = wood_theme.get(db, id=theme_id)
    if not theme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="木版主题不存在"
        )
    return theme


@router.put("/themes/{theme_id}", response_model=WoodThemeResponse)
def update_theme(
    theme_id: int,
    theme_in: WoodThemeUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    theme = wood_theme.get(db, id=theme_id)
    if not theme:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="木版主题不存在"
        )
    return wood_theme.update(db, db_obj=theme, obj_in=theme_in)


@router.delete("/themes/{theme_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_theme(
    theme_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    wood_theme.remove(db, id=theme_id)


@router.post("/cabinets", response_model=CabinetResponse, status_code=status.HTTP_201_CREATED)
def create_cabinet(
    cabinet_in: CabinetCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return cabinet.create(db, obj_in=cabinet_in)


@router.get("/cabinets", response_model=List[CabinetResponse])
def get_cabinets(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return cabinet.get_multi(db, skip=skip, limit=limit)


@router.get("/cabinets/{cabinet_id}", response_model=CabinetResponse)
def get_cabinet(
    cabinet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    cb = cabinet.get(db, id=cabinet_id)
    if not cb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="收纳柜位不存在"
        )
    return cb


@router.put("/cabinets/{cabinet_id}", response_model=CabinetResponse)
def update_cabinet(
    cabinet_id: int,
    cabinet_in: CabinetUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    cb = cabinet.get(db, id=cabinet_id)
    if not cb:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="收纳柜位不存在"
        )
    return cabinet.update(db, db_obj=cb, obj_in=cabinet_in)


@router.delete("/cabinets/{cabinet_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_cabinet(
    cabinet_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    cabinet.remove(db, id=cabinet_id)


@router.post("/guides", response_model=GuideResponse, status_code=status.HTTP_201_CREATED)
def create_guide(
    guide_in: GuideCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return guide.create(db, obj_in=guide_in)


@router.get("/guides", response_model=List[GuideResponse])
def get_guides(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return guide.get_multi(db, skip=skip, limit=limit)


@router.get("/guides/{guide_id}", response_model=GuideResponse)
def get_guide(
    guide_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    gd = guide.get(db, id=guide_id)
    if not gd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="讲解员不存在"
        )
    return gd


@router.put("/guides/{guide_id}", response_model=GuideResponse)
def update_guide(
    guide_id: int,
    guide_in: GuideUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    gd = guide.get(db, id=guide_id)
    if not gd:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="讲解员不存在"
        )
    return guide.update(db, db_obj=gd, obj_in=guide_in)


@router.delete("/guides/{guide_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_guide(
    guide_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    guide.remove(db, id=guide_id)


@router.post("/ink-batches", response_model=InkBatchResponse, status_code=status.HTTP_201_CREATED)
def create_ink_batch(
    batch_in: InkBatchCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return ink_batch.create(db, obj_in=batch_in)


@router.get("/ink-batches", response_model=List[InkBatchResponse])
def get_ink_batches(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return ink_batch.get_multi(db, skip=skip, limit=limit)


@router.get("/ink-batches/{batch_id}", response_model=InkBatchResponse)
def get_ink_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    batch = ink_batch.get(db, id=batch_id)
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="墨垫批次不存在"
        )
    return batch


@router.put("/ink-batches/{batch_id}", response_model=InkBatchResponse)
def update_ink_batch(
    batch_id: int,
    batch_in: InkBatchUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    batch = ink_batch.get(db, id=batch_id)
    if not batch:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="墨垫批次不存在"
        )
    return ink_batch.update(db, db_obj=batch, obj_in=batch_in)


@router.delete("/ink-batches/{batch_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_ink_batch(
    batch_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    ink_batch.remove(db, id=batch_id)


@router.post("/pads", response_model=InkPadResponse, status_code=status.HTTP_201_CREATED)
def create_pad(
    pad_in: InkPadCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return ink_pad.create(db, obj_in=pad_in)


@router.get("/pads", response_model=List[InkPadResponse])
def get_pads(
    skip: int = 0,
    limit: int = 100,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    return ink_pad.get_multi(db, skip=skip, limit=limit)


@router.get("/pads/{pad_id}", response_model=InkPadResponse)
def get_pad(
    pad_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    pad = ink_pad.get(db, id=pad_id)
    if not pad:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="拓包不存在"
        )
    return pad


@router.put("/pads/{pad_id}", response_model=InkPadResponse)
def update_pad(
    pad_id: int,
    pad_in: InkPadUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    pad = ink_pad.get(db, id=pad_id)
    if not pad:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="拓包不存在"
        )
    return ink_pad.update(db, db_obj=pad, obj_in=pad_in)


@router.delete("/pads/{pad_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_pad(
    pad_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    ink_pad.remove(db, id=pad_id)


@router.put("/pads/{pad_id}/reservation-config", response_model=InkPadResponse)
def update_reservation_config(
    pad_id: int,
    config_in: ReservationConfigUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    配置单个拓包预约参数。

    - **reservation_enabled**: 是否允许预约（true/false）
    - **max_reserve_minutes**: 单次预约最长保留时长（1~1440分钟，即最长24小时）

    示例请求：
    ```json
    {
      "reservation_enabled": true,
      "max_reserve_minutes": 120
    }
    ```

    示例响应包含拓包完整信息，其中 `reservation_enabled` 和 `max_reserve_minutes` 字段反映最新配置。
    """
    return reservation.update_pad_reservation_config(db, pad_id=pad_id, config_in=config_in)


@router.put("/reservation-config/batch", response_model=BatchConfigResponse)
def batch_update_reservation_config(
    config_in: ReservationConfigUpdate,
    theme_id: Optional[int] = None,
    cabinet_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    批量配置拓包预约参数。

    可按主题或柜位批量更新，也可对全部拓包生效：
    - **theme_id**: 可选，仅更新指定主题下的拓包
    - **cabinet_id**: 可选，仅更新指定柜位的拓包
    - 两者都不传时，更新全部活跃拓包

    示例请求: PUT /admin/reservation-config/batch?theme_id=1
    Body:
    ```json
    {
      "reservation_enabled": true,
      "max_reserve_minutes": 90
    }
    ```

    响应返回更新数量和匹配总数。
    """
    return reservation.batch_update_reservation_config(
        db, config_in=config_in, theme_id=theme_id, cabinet_id=cabinet_id
    )


@router.get("/reservation-config/summary", response_model=ReservationConfigSummary)
def get_reservation_config_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user)
):
    """
    获取预约配置汇总信息。

    返回：
    - 总拓包数
    - 已开启/关闭预约的拓包数
    - 预约时长配置的最小值、最大值、平均值
    """
    return reservation.get_reservation_config_summary(db)
