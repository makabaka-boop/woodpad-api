import pytest
from datetime import datetime, timedelta

from app.core.config import settings
from app.models.models import InkPad


def test_health_check(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"


def test_root(client):
    response = client.get("/")
    assert response.status_code == 200
    assert "version" in response.json()
    assert response.json()["api_prefix"] == settings.API_V1_STR


def test_login(client):
    response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()
    assert response.json()["token_type"] == "bearer"


def test_login_wrong_password(client):
    response = client.post(
        f"{settings.API_V1_STR}/auth/login",
        data={"username": "admin", "password": "wrong"}
    )
    assert response.status_code == 401


def test_login_json(client):
    response = client.post(
        f"{settings.API_V1_STR}/auth/login/json",
        json={"username": "admin", "password": "admin123"}
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_get_me(client, auth_headers):
    response = client.get(
        f"{settings.API_V1_STR}/auth/me",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["username"] == "admin"
    assert response.json()["is_admin"] == True


def test_get_me_no_auth(client):
    response = client.get(f"{settings.API_V1_STR}/auth/me")
    assert response.status_code == 401


def test_create_theme(client, auth_headers):
    response = client.post(
        f"{settings.API_V1_STR}/admin/themes",
        headers=auth_headers,
        json={"name": "新主题", "description": "测试创建主题"}
    )
    assert response.status_code == 201
    assert response.json()["name"] == "新主题"


def test_create_duplicate_theme(client, auth_headers):
    response = client.post(
        f"{settings.API_V1_STR}/admin/themes",
        headers=auth_headers,
        json={"name": "测试主题", "description": "已存在"}
    )
    assert response.status_code == 400


def test_get_themes(client, auth_headers):
    response = client.get(
        f"{settings.API_V1_STR}/admin/themes",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


def test_update_theme(client, auth_headers, test_data):
    theme_id = test_data["theme"].id
    response = client.put(
        f"{settings.API_V1_STR}/admin/themes/{theme_id}",
        headers=auth_headers,
        json={"description": "更新后的描述"}
    )
    assert response.status_code == 200
    assert response.json()["description"] == "更新后的描述"


def test_delete_theme(client, auth_headers):
    create_resp = client.post(
        f"{settings.API_V1_STR}/admin/themes",
        headers=auth_headers,
        json={"name": "待删除主题"}
    )
    theme_id = create_resp.json()["id"]
    response = client.delete(
        f"{settings.API_V1_STR}/admin/themes/{theme_id}",
        headers=auth_headers
    )
    assert response.status_code == 204


def test_create_cabinet(client, auth_headers):
    response = client.post(
        f"{settings.API_V1_STR}/admin/cabinets",
        headers=auth_headers,
        json={"location": "B-02", "description": "新柜位"}
    )
    assert response.status_code == 201


def test_create_guide(client, auth_headers):
    response = client.post(
        f"{settings.API_V1_STR}/admin/guides",
        headers=auth_headers,
        json={"name": "新讲解员", "phone": "13900139000"}
    )
    assert response.status_code == 201


def test_create_ink_batch(client, auth_headers):
    response = client.post(
        f"{settings.API_V1_STR}/admin/ink-batches",
        headers=auth_headers,
        json={"batch_number": "TEST-002", "supplier": "新供应商"}
    )
    assert response.status_code == 201


def test_create_pad(client, auth_headers, test_data):
    response = client.post(
        f"{settings.API_V1_STR}/admin/pads",
        headers=auth_headers,
        json={
            "pad_number": "PAD-003",
            "theme_id": test_data["theme"].id,
            "cabinet_id": test_data["cabinet"].id,
            "ink_batch_id": test_data["ink_batch"].id
        }
    )
    assert response.status_code == 201
    assert response.json()["status"] == "待领出"


def test_create_borrow(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    response = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    assert response.status_code == 201
    assert response.json()["borrow_status"] == "使用中"
    assert response.json()["pad"]["status"] == "使用中"


def test_create_duplicate_borrow(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )

    response = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    assert response.status_code == 400
    assert "不可领用" in response.json()["detail"]


def test_full_borrow_flow(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    borrow_response = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    assert borrow_response.status_code == 201
    record_id = borrow_response.json()["id"]

    return_response = client.post(
        f"{settings.API_V1_STR}/field/return/{record_id}",
        headers=auth_headers,
        json={"damage_note": "轻微磨损"}
    )
    assert return_response.status_code == 200
    assert return_response.json()["borrow_status"] == "待清洁"
    assert return_response.json()["damage_note"] == "轻微磨损"

    clean_response = client.post(
        f"{settings.API_V1_STR}/field/cleaning/{record_id}",
        headers=auth_headers,
        json={"note": "已清洁"}
    )
    assert clean_response.status_code == 200
    assert clean_response.json()["borrow_status"] == "待复查"

    recheck_response = client.post(
        f"{settings.API_V1_STR}/field/recheck/{record_id}",
        headers=auth_headers,
        json={"recheck_result": "合格", "recheck_note": "状态良好"}
    )
    assert recheck_response.status_code == 200
    assert recheck_response.json()["borrow_status"] == "已归还"
    assert recheck_response.json()["recheck_result"] == "合格"
    assert recheck_response.json()["pad"]["status"] == "待领出"


def test_ink_refill_flow(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=4)).isoformat()

    borrow_response = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    record_id = borrow_response.json()["id"]

    refill_response = client.post(
        f"{settings.API_V1_STR}/field/ink-refill/{record_id}",
        headers=auth_headers,
        json={"note": "补充黑色墨水"}
    )
    assert refill_response.status_code == 200
    assert refill_response.json()["borrow_status"] == "补墨中"
    assert refill_response.json()["pad"]["status"] == "补墨中"

    finish_response = client.post(
        f"{settings.API_V1_STR}/field/ink-refill/{record_id}/finish",
        headers=auth_headers
    )
    assert finish_response.status_code == 200
    assert finish_response.json()["borrow_status"] == "待复查"

    recheck_response = client.post(
        f"{settings.API_V1_STR}/field/recheck/{record_id}",
        headers=auth_headers,
        json={"recheck_result": "合格"}
    )
    assert recheck_response.status_code == 200
    assert recheck_response.json()["borrow_status"] == "已归还"


def test_get_active_borrows(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )

    response = client.get(
        f"{settings.API_V1_STR}/field/active-borrows",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)
    assert len(response.json()) >= 1


def test_query_pads(client, auth_headers, test_data):
    response = client.get(
        f"{settings.API_V1_STR}/query/pads",
        headers=auth_headers,
        params={"status": "待领出"}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_filter_pads_post(client, auth_headers, test_data):
    response = client.post(
        f"{settings.API_V1_STR}/query/pads",
        headers=auth_headers,
        json={"theme_id": test_data["theme"].id}
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_statistics(client, auth_headers):
    response = client.get(
        f"{settings.API_V1_STR}/query/statistics",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "high_loss_themes" in data
    assert "pending_clean_list" in data
    assert "duration_distribution" in data


def test_get_alerts(client, auth_headers):
    response = client.get(
        f"{settings.API_V1_STR}/query/alerts",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_summary(client, auth_headers):
    response = client.get(
        f"{settings.API_V1_STR}/query/summary",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "total_pads" in data
    assert "available_pads" in data
    assert "in_use_pads" in data


def test_invalid_status_update(client, auth_headers, test_data):
    response = client.put(
        f"{settings.API_V1_STR}/admin/pads/{test_data['pad'].id}",
        headers=auth_headers,
        json={"status": "无效状态"}
    )
    assert response.status_code == 422


def test_recheck_invalid_result(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    borrow_resp = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    record_id = borrow_resp.json()["id"]

    client.post(
        f"{settings.API_V1_STR}/field/return/{record_id}",
        headers=auth_headers,
        json={}
    )

    client.post(
        f"{settings.API_V1_STR}/field/cleaning/{record_id}",
        headers=auth_headers,
        json={}
    )

    response = client.post(
        f"{settings.API_V1_STR}/field/recheck/{record_id}",
        headers=auth_headers,
        json={"recheck_result": "无效结果"}
    )
    assert response.status_code == 422


def test_get_pad_history(client, auth_headers, test_data):
    response = client.get(
        f"{settings.API_V1_STR}/query/pad-history/{test_data['pad'].id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_get_guide_history(client, auth_headers, test_data):
    response = client.get(
        f"{settings.API_V1_STR}/query/guide-history/{test_data['guide'].id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_borrow_status_filter_with_returned(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    borrow_resp = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id, "expected_return_time": expected_return}
    )
    record_id = borrow_resp.json()["id"]

    client.post(
        f"{settings.API_V1_STR}/field/return/{record_id}",
        headers=auth_headers,
        json={}
    )
    client.post(
        f"{settings.API_V1_STR}/field/cleaning/{record_id}",
        headers=auth_headers,
        json={}
    )
    client.post(
        f"{settings.API_V1_STR}/field/recheck/{record_id}",
        headers=auth_headers,
        json={"recheck_result": "合格"}
    )

    response = client.get(
        f"{settings.API_V1_STR}/query/records",
        headers=auth_headers,
        params={"status": "已归还"}
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert all(r["borrow_status"] == "已归还" for r in data)


def test_ink_refill_note_saved(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=4)).isoformat()

    borrow_resp = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id, "expected_return_time": expected_return}
    )
    record_id = borrow_resp.json()["id"]

    refill_resp = client.post(
        f"{settings.API_V1_STR}/field/ink-refill/{record_id}",
        headers=auth_headers,
        json={"note": "补充黑色墨水两瓶"}
    )
    assert refill_resp.status_code == 200
    assert refill_resp.json()["ink_refill_note"] == "补充黑色墨水两瓶"


def test_cleaning_note_saved(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()

    borrow_resp = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id, "expected_return_time": expected_return}
    )
    record_id = borrow_resp.json()["id"]

    client.post(
        f"{settings.API_V1_STR}/field/return/{record_id}",
        headers=auth_headers,
        json={}
    )

    clean_resp = client.post(
        f"{settings.API_V1_STR}/field/cleaning/{record_id}",
        headers=auth_headers,
        json={"note": "深度清洁已完成"}
    )
    assert clean_resp.status_code == 200
    assert clean_resp.json()["cleaning_note"] == "深度清洁已完成"


def test_ink_refill_finish_time_set(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id
    expected_return = (datetime.utcnow() + timedelta(hours=4)).isoformat()

    borrow_resp = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id, "expected_return_time": expected_return}
    )
    record_id = borrow_resp.json()["id"]

    client.post(
        f"{settings.API_V1_STR}/field/ink-refill/{record_id}",
        headers=auth_headers,
        json={"note": "补墨"}
    )

    finish_resp = client.post(
        f"{settings.API_V1_STR}/field/ink-refill/{record_id}/finish",
        headers=auth_headers
    )
    assert finish_resp.status_code == 200
    assert finish_resp.json()["ink_refill_finish_time"] is not None


def test_overdue_appears_in_alerts(client, auth_headers, test_data, db_session):
    from app.models.models import BorrowRecord
    from app.core.security import get_password_hash
    from app.core.database import get_db

    pad = test_data["pad"]
    guide = test_data["guide"]

    record = BorrowRecord(
        pad_id=pad.id,
        guide_id=guide.id,
        borrow_time=datetime.utcnow() - timedelta(hours=5),
        expected_return_time=datetime.utcnow() - timedelta(hours=3),
        borrow_status="使用中",
        is_overdue=True
    )
    db_session.add(record)
    db_session.commit()
    db_session.refresh(record)

    alerts_resp = client.get(
        f"{settings.API_V1_STR}/query/alerts",
        headers=auth_headers
    )
    assert alerts_resp.status_code == 200
    alerts = alerts_resp.json()
    overdue_alerts = [a for a in alerts if a["alert_type"] == "归还超时"]
    assert len(overdue_alerts) >= 1


def test_create_reservation_by_pad(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "已预约待领取"
    assert data["pad_id"] == pad_id
    assert data["guide_id"] == guide_id
    assert data["expire_time"] is not None


def test_create_reservation_by_theme(client, auth_headers, test_data):
    theme_id = test_data["theme"].id
    guide_id = test_data["guide"].id

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={
            "theme_id": theme_id,
            "guide_id": guide_id
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "已预约待领取"
    assert data["pad_id"] is not None


def test_create_reservation_by_cabinet(client, auth_headers, test_data):
    cabinet_id = test_data["cabinet"].id
    guide_id = test_data["guide"].id

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={
            "cabinet_id": cabinet_id,
            "guide_id": guide_id
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["status"] == "已预约待领取"


def test_reservation_sets_pad_status(client, auth_headers, test_data, db_session):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )

    pad = db_session.query(InkPad).filter(InkPad.id == pad_id).first()
    db_session.refresh(pad)
    assert pad.status == "已预约待领取"


def test_reserved_pad_cannot_be_borrowed(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )

    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()
    response = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    assert response.status_code == 400
    assert "已被预约" in response.json()["detail"]


def test_pickup_reservation(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_response.json()["id"]

    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()
    pickup_response = client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/pickup",
        headers=auth_headers,
        json={"expected_return_time": expected_return}
    )
    assert pickup_response.status_code == 200
    borrow_data = pickup_response.json()
    assert borrow_data["borrow_status"] == "使用中"
    assert borrow_data["reservation_id"] == reservation_id
    assert borrow_data["pad"]["status"] == "使用中"


def test_cancel_reservation(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_response.json()["id"]

    cancel_response = client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers,
        params={"reason": "临时有事"}
    )
    assert cancel_response.status_code == 200
    data = cancel_response.json()
    assert data["status"] == "已取消"
    assert data["cancel_reason"] == "临时有事"


def test_cancel_reservation_restores_pad(client, auth_headers, test_data, db_session):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_response.json()["id"]

    client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers
    )

    pad = db_session.query(InkPad).filter(InkPad.id == pad_id).first()
    db_session.refresh(pad)
    assert pad.status == "待领出"


def test_reservation_no_filter_error(client, auth_headers, test_data):
    guide_id = test_data["guide"].id

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"guide_id": guide_id}
    )
    assert response.status_code == 400
    assert "至少一项" in response.json()["detail"]


def test_reservation_disabled_pad(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.put(
        f"{settings.API_V1_STR}/admin/pads/{pad_id}/reservation-config",
        headers=auth_headers,
        json={"reservation_enabled": False}
    )

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    assert response.status_code == 400
    assert "未开启预约" in response.json()["detail"]


def test_update_reservation_config(client, auth_headers, test_data):
    pad_id = test_data["pad"].id

    response = client.put(
        f"{settings.API_V1_STR}/admin/pads/{pad_id}/reservation-config",
        headers=auth_headers,
        json={"reservation_enabled": True, "max_reserve_minutes": 120}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["reservation_enabled"] == True
    assert data["max_reserve_minutes"] == 120


def test_query_reservations(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )

    response = client.get(
        f"{settings.API_V1_STR}/query/reservations",
        headers=auth_headers,
        params={"status": "已预约待领取"}
    )
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    assert all(r["status"] == "已预约待领取" for r in data)


def test_reservation_statistics(client, auth_headers, test_data):
    response = client.get(
        f"{settings.API_V1_STR}/query/reservation-statistics",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "conversion_rate" in data
    assert "timeout_stats" in data
    assert "theme_heat" in data
    assert "total_reservations" in data["conversion_rate"]
    assert "conversion_rate" in data["conversion_rate"]
    assert "total_timeout_releases" in data["timeout_stats"]


def test_reservation_auto_cancel_on_status_change(client, auth_headers, test_data, db_session):
    from app.models.models import Reservation

    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    resv = db_session.query(Reservation).filter(Reservation.id == reservation_id).first()
    resv.status = "已预约待领取"
    resv.pad_id = test_data["pad2"].id
    db_session.commit()

    pad2_id = test_data["pad2"].id
    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()
    borrow_resp = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad2_id,
            "guide_id": guide_id,
            "expected_return_time": expected_return
        }
    )
    record_id = borrow_resp.json()["id"]

    client.post(
        f"{settings.API_V1_STR}/field/return/{record_id}",
        headers=auth_headers,
        json={}
    )

    db_session.refresh(resv)
    assert resv.status == "已取消"
    assert "待清洁" in resv.cancel_reason


def test_reservation_timeout_release(client, auth_headers, test_data, db_session):
    from app.models.models import Reservation

    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    resv = db_session.query(Reservation).filter(Reservation.id == reservation_id).first()
    resv.expire_time = datetime.utcnow() - timedelta(minutes=5)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/query/reservations",
        headers=auth_headers
    )
    assert response.status_code == 200

    db_session.refresh(resv)
    assert resv.status == "超时释放"

    pad = db_session.query(InkPad).filter(InkPad.id == pad_id).first()
    db_session.refresh(pad)
    assert pad.status == "待领出"


def test_get_global_reservation_config(client, auth_headers):
    response = client.get(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "reservation_enabled" in data
    assert "max_reserve_minutes" in data
    assert "upcoming_reminder_minutes" in data
    assert "auto_release_enabled" in data


def test_update_global_reservation_config(client, auth_headers):
    update_data = {
        "reservation_enabled": True,
        "max_reserve_minutes": 120,
        "upcoming_reminder_minutes": 20,
        "auto_release_enabled": True
    }
    response = client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json=update_data
    )
    assert response.status_code == 200
    data = response.json()
    assert data["max_reserve_minutes"] == 120
    assert data["upcoming_reminder_minutes"] == 20

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": True,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        }
    )


def test_get_reservation_detail(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == reservation_id
    assert data["pad_id"] == pad_id
    assert data["guide_id"] == guide_id
    assert data["status"] == "已预约待领取"

    client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers
    )


def test_get_guide_active_reservations(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/guide/{guide_id}/active",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(r["guide_id"] == guide_id and r["status"] == "已预约待领取" for r in data)


def test_get_guide_reservation_history(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]
    client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers
    )

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/guide/{guide_id}/history",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1


def test_cancel_reservation_with_body(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel-with-body",
        headers=auth_headers,
        json={"reason": "请求体方式取消测试"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "已取消"
    assert data["cancel_reason"] == "请求体方式取消测试"


def test_get_upcoming_expiring_reservations(client, auth_headers, test_data, db_session):
    from app.models.models import Reservation

    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    resv = db_session.query(Reservation).filter(Reservation.id == reservation_id).first()
    resv.expire_time = datetime.utcnow() + timedelta(minutes=5)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/upcoming-expiring?within_minutes=10",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(item["reservation_id"] == reservation_id for item in data)

    client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers
    )


def test_release_expired_reservations_endpoint(client, auth_headers, test_data, db_session):
    from app.models.models import Reservation

    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    resv = db_session.query(Reservation).filter(Reservation.id == reservation_id).first()
    resv.expire_time = datetime.utcnow() - timedelta(minutes=5)
    db_session.commit()

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations/release-expired",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert any(r["id"] == reservation_id and r["status"] == "超时释放" for r in data)


def test_reservation_alerts_in_alerts(client, auth_headers, test_data, db_session):
    from app.models.models import Reservation

    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    resv = db_session.query(Reservation).filter(Reservation.id == reservation_id).first()
    resv.expire_time = datetime.utcnow() - timedelta(minutes=5)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/query/alerts",
        headers=auth_headers
    )
    assert response.status_code == 200
    alerts = response.json()
    alert_types = [a["alert_type"] for a in alerts]
    assert "预约已过期未领取" in alert_types

    db_session.refresh(resv)
    resv.expire_time = datetime.utcnow() + timedelta(minutes=5)
    resv.status = "已预约待领取"
    pad = db_session.query(InkPad).filter(InkPad.id == pad_id).first()
    pad.status = "已预约待领取"
    db_session.commit()

    response2 = client.get(
        f"{settings.API_V1_STR}/query/alerts",
        headers=auth_headers
    )
    alerts2 = response2.json()
    alert_types2 = [a["alert_type"] for a in alerts2]
    assert "预约即将过期" in alert_types2

    client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers
    )


def test_query_module_reservation_endpoints(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    config_resp = client.get(
        f"{settings.API_V1_STR}/query/reservation-config",
        headers=auth_headers
    )
    assert config_resp.status_code == 200

    detail_resp = client.get(
        f"{settings.API_V1_STR}/query/reservations/{reservation_id}",
        headers=auth_headers
    )
    assert detail_resp.status_code == 200
    assert detail_resp.json()["id"] == reservation_id

    upcoming_resp = client.get(
        f"{settings.API_V1_STR}/query/reservations/upcoming",
        headers=auth_headers
    )
    assert upcoming_resp.status_code == 200

    expired_resp = client.get(
        f"{settings.API_V1_STR}/query/reservations/expired",
        headers=auth_headers
    )
    assert expired_resp.status_code == 200

    client.post(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}/cancel",
        headers=auth_headers
    )


def test_disable_global_reservation(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": False,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        }
    )

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    assert response.status_code == 400
    assert "未开启预约功能" in response.json()["detail"]

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": True,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        }
    )


def test_auto_release_disabled_no_auto_release(client, db_session, auth_headers, test_data):
    guide_id = test_data["guide"].id
    theme_id = test_data["theme"].id
    cabinet_id = test_data["cabinet"].id
    ink_batch_id = test_data["ink_batch"].id

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": True,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": False
        }
    )

    response = client.post(
        f"{settings.API_V1_STR}/admin/pads",
        headers=auth_headers,
        json={
            "pad_number": "P-AUTOREL-01",
            "theme_id": theme_id,
            "cabinet_id": cabinet_id,
            "ink_batch_id": ink_batch_id
        }
    )
    assert response.status_code == 201
    pad_id = response.json()["id"]

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    assert response.status_code == 201
    reservation_id = response.json()["id"]

    from datetime import datetime, timedelta
    from app.models.models import Reservation
    res = db_session.query(Reservation).get(reservation_id)
    res.expire_time = datetime.utcnow() - timedelta(minutes=5)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/expired-unclaimed",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert len(response.json()) == 0

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert response.json()["status"] == "已预约待领取"

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations/release-expired",
        headers=auth_headers
    )
    assert response.status_code == 200
    assert len(response.json()) == 1

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}",
        headers=auth_headers
    )
    assert response.json()["status"] == "超时释放"

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": True,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        }
    )


def test_global_max_reserve_minutes_affects_new_reservations(client, db_session, auth_headers, test_data):
    guide_id = test_data["guide"].id
    theme_id = test_data["theme"].id
    cabinet_id = test_data["cabinet"].id
    ink_batch_id = test_data["ink_batch"].id

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": True,
            "max_reserve_minutes": 120,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        }
    )

    response = client.post(
        f"{settings.API_V1_STR}/admin/pads",
        headers=auth_headers,
        json={
            "pad_number": "P-GLOBAL-01",
            "theme_id": theme_id,
            "cabinet_id": cabinet_id,
            "ink_batch_id": ink_batch_id
        }
    )
    assert response.status_code == 201
    pad_id = response.json()["id"]

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    assert response.status_code == 201
    data = response.json()
    from datetime import datetime
    reserve_time = datetime.fromisoformat(data["reserve_time"])
    expire_time = datetime.fromisoformat(data["expire_time"])
    diff_minutes = (expire_time - reserve_time).total_seconds() / 60
    assert abs(diff_minutes - 120) < 1

    client.post(
        f"{settings.API_V1_STR}/field/reservations/{data['id']}/cancel",
        headers=auth_headers
    )

    client.put(
        f"{settings.API_V1_STR}/admin/pads/{pad_id}/reservation-config",
        headers=auth_headers,
        json={"max_reserve_minutes": 30}
    )

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    assert response.status_code == 201
    data = response.json()
    reserve_time = datetime.fromisoformat(data["reserve_time"])
    expire_time = datetime.fromisoformat(data["expire_time"])
    diff_minutes = (expire_time - reserve_time).total_seconds() / 60
    assert abs(diff_minutes - 30) < 1

    client.put(
        f"{settings.API_V1_STR}/admin/reservation-global-config",
        headers=auth_headers,
        json={
            "reservation_enabled": True,
            "max_reserve_minutes": 60,
            "upcoming_reminder_minutes": 10,
            "auto_release_enabled": True
        }
    )


def test_reservation_history_refreshes_expired_status(client, db_session, auth_headers, test_data):
    guide_id = test_data["guide"].id
    theme_id = test_data["theme"].id
    cabinet_id = test_data["cabinet"].id
    ink_batch_id = test_data["ink_batch"].id

    response = client.post(
        f"{settings.API_V1_STR}/admin/pads",
        headers=auth_headers,
        json={
            "pad_number": "P-HIST-01",
            "theme_id": theme_id,
            "cabinet_id": cabinet_id,
            "ink_batch_id": ink_batch_id
        }
    )
    assert response.status_code == 201
    pad_id = response.json()["id"]

    response = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    assert response.status_code == 201
    reservation_id = response.json()["id"]

    from datetime import datetime, timedelta
    from app.models.models import Reservation, InkPad
    res = db_session.query(Reservation).get(reservation_id)
    res.expire_time = datetime.utcnow() - timedelta(minutes=5)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/guide/{guide_id}/history",
        headers=auth_headers
    )
    assert response.status_code == 200
    history = response.json()
    hist_for_pad = [h for h in history if h["pad_id"] == pad_id]
    assert len(hist_for_pad) == 1
    assert hist_for_pad[0]["status"] == "超时释放"

    pad = db_session.query(InkPad).get(pad_id)
    assert pad.status == "待领出"
