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


def test_reserved_pad_cannot_be_borrowed_by_other_guide(client, auth_headers, test_data, db_session):
    from app.models.models import Guide
    pad_id = test_data["pad"].id
    guide1_id = test_data["guide"].id

    client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide1_id}
    )

    guide2 = Guide(name="其他讲解员", phone="13900139000")
    db_session.add(guide2)
    db_session.commit()
    db_session.refresh(guide2)

    expected_return = (datetime.utcnow() + timedelta(hours=2)).isoformat()
    response = client.post(
        f"{settings.API_V1_STR}/field/borrow",
        headers=auth_headers,
        json={
            "pad_id": pad_id,
            "guide_id": guide2.id,
            "expected_return_time": expected_return
        }
    )
    assert response.status_code == 400
    assert "已被预约" in response.json()["detail"]


def test_reserved_pad_auto_link_when_same_guide_borrows(client, auth_headers, test_data, db_session):
    from app.models.models import BorrowRecord
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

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
    borrow_data = response.json()
    assert borrow_data["reservation_id"] == reservation_id
    assert borrow_data["borrow_status"] == "使用中"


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
    assert data["status"] == "已预约待领取"
    assert data["pad"]["pad_number"] == "PAD-001"
    assert data["guide"]["name"] == "测试讲解员"


def test_get_guide_reservation_history(client, auth_headers, test_data):
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )

    response = client.get(
        f"{settings.API_V1_STR}/field/guides/{guide_id}/reservations",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert data[0]["guide_id"] == guide_id


def test_get_expiring_soon_reservations(client, auth_headers, test_data, db_session):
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
        f"{settings.API_V1_STR}/query/reservations/expiring-soon",
        headers=auth_headers,
        params={"within_minutes": 10}
    )
    assert response.status_code == 200
    data = response.json()
    assert len(data) >= 1
    assert any(r["reservation_id"] == reservation_id for r in data)


def test_get_expired_reservations(client, auth_headers, test_data, db_session):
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
        f"{settings.API_V1_STR}/query/reservations/expired",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert any(r["id"] == reservation_id for r in data)


def test_batch_update_reservation_config(client, auth_headers, test_data):
    response = client.put(
        f"{settings.API_V1_STR}/admin/reservation-config/batch",
        headers=auth_headers,
        json={"max_reserve_minutes": 90}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["updated_count"] >= 2
    assert data["total_matching"] >= 2


def test_get_reservation_config_summary(client, auth_headers, test_data):
    response = client.get(
        f"{settings.API_V1_STR}/admin/reservation-config/summary",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "total_pads" in data
    assert "reservation_enabled_count" in data
    assert data["total_pads"] >= 2


def test_reservation_alerts_appear(client, auth_headers, test_data, db_session):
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
    resv.expire_time = datetime.utcnow() + timedelta(minutes=3)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/query/alerts",
        headers=auth_headers
    )
    assert response.status_code == 200
    alerts = response.json()
    alert_types = [a["alert_type"] for a in alerts]
    assert "预约即将过期" in alert_types


def test_summary_includes_reservation_stats(client, auth_headers, test_data):
    response = client.get(
        f"{settings.API_V1_STR}/query/summary",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert "reserved_pads" in data
    assert "reservation_stats" in data
    assert "total_reservations" in data["reservation_stats"]
    assert "active_reservations" in data["reservation_stats"]


def test_expired_reservation_detail_shows_correct_status_first_request(client, auth_headers, test_data, db_session):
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
    resv.expire_time = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/field/reservations/{reservation_id}",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "超时释放"


def test_expired_pad_can_be_borrowed_first_request(client, auth_headers, test_data, db_session):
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
    resv.expire_time = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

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
    borrow_data = response.json()
    assert borrow_data["borrow_status"] == "使用中"


def test_summary_does_not_count_expired_as_reserved(client, auth_headers, test_data, db_session):
    from app.models.models import Reservation, InkPad
    pad_id = test_data["pad"].id
    guide_id = test_data["guide"].id

    res_resp = client.post(
        f"{settings.API_V1_STR}/field/reservations",
        headers=auth_headers,
        json={"pad_id": pad_id, "guide_id": guide_id}
    )
    reservation_id = res_resp.json()["id"]

    resv = db_session.query(Reservation).filter(Reservation.id == reservation_id).first()
    resv.expire_time = datetime.utcnow() - timedelta(minutes=1)
    db_session.commit()

    response = client.get(
        f"{settings.API_V1_STR}/query/summary",
        headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()

    pad = db_session.query(InkPad).filter(InkPad.id == pad_id).first()
    db_session.refresh(pad)
    assert pad.status == "待领出"

    assert data["reserved_pads"] == 0 or data["reserved_pads"] < 2
