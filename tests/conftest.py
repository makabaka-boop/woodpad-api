import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from datetime import datetime, timedelta

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from main import app
from app.core.config import settings
from app.core.database import Base, get_db
from app.core.security import get_password_hash
from app.models.models import User, WoodTheme, Cabinet, Guide, InkBatch, InkPad, Reservation, SystemConfig
from app.crud.crud_reservation import reservation as reservation_crud
import json


@pytest.fixture(scope="function")
def db_engine(tmp_path):
    db_file = tmp_path / "test.db"
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{db_file}"
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
    Base.metadata.create_all(bind=engine)
    yield engine
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if db_file.exists():
        db_file.unlink()


@pytest.fixture(scope="function")
def db_session(db_engine):
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=db_engine)
    db = TestingSessionLocal()

    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            is_admin=True
        )
        db.add(admin)
        db.commit()
        db.refresh(admin)

    theme = WoodTheme(name="测试主题", description="测试用主题")
    db.add(theme)

    cabinet = Cabinet(location="A-01", description="测试柜位")
    db.add(cabinet)

    guide = Guide(name="测试讲解员", phone="13800138000")
    db.add(guide)

    ink_batch = InkBatch(
        batch_number="TEST-001",
        production_date=datetime.utcnow(),
        supplier="测试供应商"
    )
    db.add(ink_batch)

    db.commit()
    db.refresh(theme)
    db.refresh(cabinet)
    db.refresh(guide)
    db.refresh(ink_batch)

    pad = InkPad(
        pad_number="PAD-001",
        theme_id=theme.id,
        cabinet_id=cabinet.id,
        ink_batch_id=ink_batch.id,
        status="待领出",
        is_active=True,
        reservation_enabled=True,
        max_reserve_minutes=60
    )
    db.add(pad)

    pad2 = InkPad(
        pad_number="PAD-002",
        theme_id=theme.id,
        cabinet_id=cabinet.id,
        ink_batch_id=ink_batch.id,
        status="待领出",
        is_active=True,
        reservation_enabled=True,
        max_reserve_minutes=60
    )
    db.add(pad2)

    db.commit()

    config_key = "reservation_global_config"
    existing_config = db.query(SystemConfig).filter(SystemConfig.config_key == config_key).first()
    if not existing_config:
        default_config = json.dumps({
            "reservation_enabled": True,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        })
        db_config = SystemConfig(
            config_key=config_key,
            config_value=default_config,
            description="全局预约配置"
        )
        db.add(db_config)
        db.commit()

    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    yield db

    db.close()
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def client(db_session):
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="function")
def auth_headers(client):
    response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": "admin", "password": "admin123"}
    )
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="function")
def test_data(db_session):
    theme = db_session.query(WoodTheme).first()
    cabinet = db_session.query(Cabinet).first()
    guide = db_session.query(Guide).first()
    ink_batch = db_session.query(InkBatch).first()
    pad = db_session.query(InkPad).filter(InkPad.pad_number == "PAD-001").first()
    pad2 = db_session.query(InkPad).filter(InkPad.pad_number == "PAD-002").first()

    return {
        "theme": theme,
        "cabinet": cabinet,
        "guide": guide,
        "ink_batch": ink_batch,
        "pad": pad,
        "pad2": pad2
    }
