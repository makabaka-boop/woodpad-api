from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean, Float
from sqlalchemy.orm import relationship
from datetime import datetime

from app.core.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_admin = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)


class WoodTheme(Base):
    __tablename__ = "wood_themes"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, index=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    pads = relationship("InkPad", back_populates="theme")


class Cabinet(Base):
    __tablename__ = "cabinets"

    id = Column(Integer, primary_key=True, index=True)
    location = Column(String(100), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    pads = relationship("InkPad", back_populates="cabinet")


class Guide(Base):
    __tablename__ = "guides"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(50), unique=True, nullable=False)
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    borrow_records = relationship("BorrowRecord", back_populates="guide")


class InkBatch(Base):
    __tablename__ = "ink_batches"

    id = Column(Integer, primary_key=True, index=True)
    batch_number = Column(String(50), unique=True, nullable=False)
    production_date = Column(DateTime, nullable=True)
    expiration_date = Column(DateTime, nullable=True)
    supplier = Column(String(100), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    pads = relationship("InkPad", back_populates="ink_batch")


class InkPad(Base):
    __tablename__ = "ink_pads"

    id = Column(Integer, primary_key=True, index=True)
    pad_number = Column(String(50), unique=True, nullable=False)
    theme_id = Column(Integer, ForeignKey("wood_themes.id"), nullable=False)
    cabinet_id = Column(Integer, ForeignKey("cabinets.id"), nullable=False)
    ink_batch_id = Column(Integer, ForeignKey("ink_batches.id"), nullable=False)
    status = Column(String(20), default="待领出", nullable=False)
    is_active = Column(Boolean, default=True)
    loss_count = Column(Integer, default=0)
    remark = Column(Text, nullable=True)
    reservation_enabled = Column(Boolean, default=True)
    max_reserve_minutes = Column(Integer, nullable=True, default=None)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    theme = relationship("WoodTheme", back_populates="pads")
    cabinet = relationship("Cabinet", back_populates="pads")
    ink_batch = relationship("InkBatch", back_populates="pads")
    borrow_records = relationship("BorrowRecord", back_populates="pad", cascade="all, delete-orphan")
    reservations = relationship("Reservation", back_populates="pad", cascade="all, delete-orphan")


class BorrowRecord(Base):
    __tablename__ = "borrow_records"

    id = Column(Integer, primary_key=True, index=True)
    pad_id = Column(Integer, ForeignKey("ink_pads.id"), nullable=False)
    guide_id = Column(Integer, ForeignKey("guides.id"), nullable=False)
    borrow_time = Column(DateTime, default=datetime.utcnow)
    expected_return_time = Column(DateTime, nullable=False)
    actual_return_time = Column(DateTime, nullable=True)
    borrow_status = Column(String(20), default="使用中", nullable=False)
    damage_note = Column(Text, nullable=True)
    ink_refill_time = Column(DateTime, nullable=True)
    ink_refill_finish_time = Column(DateTime, nullable=True)
    ink_refill_note = Column(Text, nullable=True)
    cleaning_time = Column(DateTime, nullable=True)
    cleaning_note = Column(Text, nullable=True)
    recheck_time = Column(DateTime, nullable=True)
    recheck_result = Column(String(20), nullable=True)
    recheck_note = Column(Text, nullable=True)
    is_overdue = Column(Boolean, default=False)
    reservation_id = Column(Integer, ForeignKey("reservations.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    pad = relationship("InkPad", back_populates="borrow_records")
    guide = relationship("Guide", back_populates="borrow_records")


class Reservation(Base):
    __tablename__ = "reservations"

    id = Column(Integer, primary_key=True, index=True)
    pad_id = Column(Integer, ForeignKey("ink_pads.id"), nullable=True)
    guide_id = Column(Integer, ForeignKey("guides.id"), nullable=False)
    theme_id = Column(Integer, ForeignKey("wood_themes.id"), nullable=True)
    cabinet_id = Column(Integer, ForeignKey("cabinets.id"), nullable=True)
    status = Column(String(20), default="已预约待领取", nullable=False)
    reserve_time = Column(DateTime, default=datetime.utcnow)
    expire_time = Column(DateTime, nullable=False)
    pickup_time = Column(DateTime, nullable=True)
    cancel_time = Column(DateTime, nullable=True)
    cancel_reason = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    pad = relationship("InkPad", back_populates="reservations")
    guide = relationship("Guide")
    theme = relationship("WoodTheme")
    cabinet = relationship("Cabinet")


class SystemConfig(Base):
    __tablename__ = "system_configs"

    id = Column(Integer, primary_key=True, index=True)
    config_key = Column(String(50), unique=True, index=True, nullable=False)
    config_value = Column(Text, nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
