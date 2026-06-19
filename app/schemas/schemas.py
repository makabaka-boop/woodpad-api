from pydantic import BaseModel, Field, field_validator
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


PAD_STATUS = ["待领出", "已预约待领取", "使用中", "待清洁", "待复查", "补墨中", "恢复可用", "停用留置"]
BORROW_STATUS = ["使用中", "待清洁", "待复查", "补墨中", "已归还", "已停用"]
ALL_STATUS = list(dict.fromkeys(PAD_STATUS + BORROW_STATUS))
RECHECK_RESULT = ["合格", "不合格", "需维修"]
RESERVATION_STATUS = ["已预约待领取", "已领取", "已取消", "超时释放"]
CANCEL_TRIGGER_STATUSES = ["补墨中", "待清洁", "待复查", "停用留置"]


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class UserLogin(BaseModel):
    username: str
    password: str


class UserResponse(BaseModel):
    id: int
    username: str
    is_admin: bool
    created_at: datetime

    class Config:
        from_attributes = True


class WoodThemeBase(BaseModel):
    name: str = Field(..., max_length=100)
    description: Optional[str] = None


class WoodThemeCreate(WoodThemeBase):
    pass


class WoodThemeUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None


class WoodThemeResponse(WoodThemeBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class CabinetBase(BaseModel):
    location: str = Field(..., max_length=100)
    description: Optional[str] = None


class CabinetCreate(CabinetBase):
    pass


class CabinetUpdate(BaseModel):
    location: Optional[str] = Field(None, max_length=100)
    description: Optional[str] = None


class CabinetResponse(CabinetBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class GuideBase(BaseModel):
    name: str = Field(..., max_length=50)
    phone: Optional[str] = Field(None, max_length=20)


class GuideCreate(GuideBase):
    pass


class GuideUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=50)
    phone: Optional[str] = Field(None, max_length=20)


class GuideResponse(GuideBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class InkBatchBase(BaseModel):
    batch_number: str = Field(..., max_length=50)
    production_date: Optional[datetime] = None
    expiration_date: Optional[datetime] = None
    supplier: Optional[str] = Field(None, max_length=100)


class InkBatchCreate(InkBatchBase):
    pass


class InkBatchUpdate(BaseModel):
    batch_number: Optional[str] = Field(None, max_length=50)
    production_date: Optional[datetime] = None
    expiration_date: Optional[datetime] = None
    supplier: Optional[str] = Field(None, max_length=100)


class InkBatchResponse(InkBatchBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True


class InkPadBase(BaseModel):
    pad_number: str = Field(..., max_length=50)
    theme_id: int
    cabinet_id: int
    ink_batch_id: int
    remark: Optional[str] = None
    reservation_enabled: Optional[bool] = True
    max_reserve_minutes: Optional[int] = None


class InkPadCreate(InkPadBase):
    pass


class InkPadUpdate(BaseModel):
    pad_number: Optional[str] = Field(None, max_length=50)
    theme_id: Optional[int] = None
    cabinet_id: Optional[int] = None
    ink_batch_id: Optional[int] = None
    status: Optional[str] = Field(None)
    is_active: Optional[bool] = None
    remark: Optional[str] = None
    reservation_enabled: Optional[bool] = None
    max_reserve_minutes: Optional[int] = None

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in PAD_STATUS:
            raise ValueError(f"状态必须是以下值之一: {PAD_STATUS}")
        return v


class InkPadResponse(InkPadBase):
    id: int
    status: str
    is_active: bool
    loss_count: int
    reservation_enabled: bool
    max_reserve_minutes: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    theme: WoodThemeResponse
    cabinet: CabinetResponse
    ink_batch: InkBatchResponse

    class Config:
        from_attributes = True


class InkPadSimpleResponse(BaseModel):
    id: int
    pad_number: str
    status: str
    theme_name: str
    cabinet_location: str

    @field_validator('theme_name', mode='before')
    @classmethod
    def get_theme_name(cls, v: Any) -> str:
        if isinstance(v, str):
            return v
        if hasattr(v, 'name'):
            return v.name
        return ""

    @field_validator('cabinet_location', mode='before')
    @classmethod
    def get_cabinet_location(cls, v: Any) -> str:
        if isinstance(v, str):
            return v
        if hasattr(v, 'location'):
            return v.location
        return ""

    class Config:
        from_attributes = True


class BorrowRecordBase(BaseModel):
    pad_id: int
    guide_id: int
    expected_return_time: datetime


class BorrowCreate(BorrowRecordBase):
    pass


class BorrowReturn(BaseModel):
    actual_return_time: Optional[datetime] = None
    damage_note: Optional[str] = None


class InkRefill(BaseModel):
    note: Optional[str] = None


class CleaningRecord(BaseModel):
    note: Optional[str] = None


class RecheckRecord(BaseModel):
    recheck_result: str = Field(...)
    recheck_note: Optional[str] = None

    @field_validator('recheck_result')
    @classmethod
    def validate_recheck_result(cls, v: str) -> str:
        if v not in RECHECK_RESULT:
            raise ValueError(f"复查结果必须是以下值之一: {RECHECK_RESULT}")
        return v


class BorrowRecordResponse(BaseModel):
    id: int
    pad_id: int
    guide_id: int
    borrow_time: datetime
    expected_return_time: datetime
    actual_return_time: Optional[datetime]
    borrow_status: str
    damage_note: Optional[str] = None
    ink_refill_time: Optional[datetime] = None
    ink_refill_finish_time: Optional[datetime] = None
    ink_refill_note: Optional[str] = None
    cleaning_time: Optional[datetime] = None
    cleaning_note: Optional[str] = None
    recheck_time: Optional[datetime] = None
    recheck_result: Optional[str]
    recheck_note: Optional[str]
    is_overdue: bool
    reservation_id: Optional[int] = None
    created_at: datetime
    updated_at: datetime
    pad: InkPadSimpleResponse
    guide: GuideResponse

    @field_validator('pad', mode='before')
    @classmethod
    def serialize_pad(cls, v: Any) -> Dict[str, Any]:
        if isinstance(v, dict):
            return v
        if hasattr(v, 'id'):
            return {
                'id': v.id,
                'pad_number': v.pad_number,
                'status': v.status,
                'theme_name': v.theme.name if v.theme else '',
                'cabinet_location': v.cabinet.location if v.cabinet else ''
            }
        return v

    class Config:
        from_attributes = True


class BorrowRecordDetailResponse(BorrowRecordResponse):
    pad: InkPadResponse


class QueryFilter(BaseModel):
    theme_id: Optional[int] = None
    cabinet_id: Optional[int] = None
    status: Optional[str] = None
    guide_id: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in ALL_STATUS:
            raise ValueError(f"状态必须是以下值之一: {ALL_STATUS}")
        return v


class HighLossTheme(BaseModel):
    theme_id: int
    theme_name: str
    loss_count: int
    pad_count: int


class PendingCleanItem(BaseModel):
    record_id: int
    pad_id: int
    pad_number: str
    theme_name: str
    guide_name: str
    return_time: datetime
    overdue_hours: float


class DurationDistribution(BaseModel):
    range: str
    count: int


class StatisticsResponse(BaseModel):
    high_loss_themes: List[HighLossTheme]
    pending_clean_list: List[PendingCleanItem]
    duration_distribution: List[DurationDistribution]


class AlertResponse(BaseModel):
    alert_type: str
    message: str
    details: Dict[str, Any]
    level: str


class ReservationCreate(BaseModel):
    pad_id: Optional[int] = None
    guide_id: int
    theme_id: Optional[int] = None
    cabinet_id: Optional[int] = None


class ReservationConfigUpdate(BaseModel):
    reservation_enabled: Optional[bool] = None
    max_reserve_minutes: Optional[int] = Field(None, ge=1, le=1440)


class ReservationResponse(BaseModel):
    id: int
    pad_id: Optional[int]
    guide_id: int
    theme_id: Optional[int]
    cabinet_id: Optional[int]
    status: str
    reserve_time: datetime
    expire_time: datetime
    pickup_time: Optional[datetime]
    cancel_time: Optional[datetime]
    cancel_reason: Optional[str]
    created_at: datetime
    updated_at: datetime
    pad: Optional[InkPadSimpleResponse] = None
    guide: GuideResponse
    theme: Optional[WoodThemeResponse] = None
    cabinet: Optional[CabinetResponse] = None

    @field_validator('pad', mode='before')
    @classmethod
    def serialize_pad(cls, v: Any) -> Optional[Dict[str, Any]]:
        if v is None:
            return None
        if isinstance(v, dict):
            return v
        if hasattr(v, 'id'):
            return {
                'id': v.id,
                'pad_number': v.pad_number,
                'status': v.status,
                'theme_name': v.theme.name if v.theme else '',
                'cabinet_location': v.cabinet.location if v.cabinet else ''
            }
        return v

    class Config:
        from_attributes = True


class ReservationFilter(BaseModel):
    status: Optional[str] = None
    guide_id: Optional[int] = None
    theme_id: Optional[int] = None
    cabinet_id: Optional[int] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None

    @field_validator('status')
    @classmethod
    def validate_status(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in RESERVATION_STATUS:
            raise ValueError(f"预约状态必须是以下值之一: {RESERVATION_STATUS}")
        return v


class ReservationPickupBorrow(BaseModel):
    expected_return_time: datetime


class ReservationConversionRate(BaseModel):
    total_reservations: int
    picked_up: int
    conversion_rate: float


class ReservationTimeoutStats(BaseModel):
    total_timeout_releases: int


class ThemeReservationHeat(BaseModel):
    theme_id: int
    theme_name: str
    reservation_count: int


class ReservationStatisticsResponse(BaseModel):
    conversion_rate: ReservationConversionRate
    timeout_stats: ReservationTimeoutStats
    theme_heat: List[ThemeReservationHeat]


class ReservationCancel(BaseModel):
    reason: Optional[str] = None


class UpcomingExpiringItem(BaseModel):
    reservation_id: int
    pad_id: int
    pad_number: str
    guide_id: int
    guide_name: str
    theme_name: str
    cabinet_location: str
    reserve_time: datetime
    expire_time: datetime
    remaining_minutes: int


class ExpiredUnclaimedItem(BaseModel):
    reservation_id: int
    pad_id: int
    pad_number: str
    guide_id: int
    guide_name: str
    theme_name: str
    cabinet_location: str
    reserve_time: datetime
    expire_time: datetime
    expired_minutes: int


class GlobalReservationConfig(BaseModel):
    reservation_enabled: bool = True
    max_reserve_minutes: int = Field(60, ge=1, le=1440)
    upcoming_reminder_minutes: int = Field(10, ge=1, le=60)
    auto_release_enabled: bool = True


class GlobalReservationConfigResponse(GlobalReservationConfig):
    updated_at: datetime

    class Config:
        from_attributes = True
