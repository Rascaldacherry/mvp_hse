import re
from datetime import datetime, timedelta, timezone

import pytest
import sqlalchemy as sa

from gifty.models import User, UserSession
from gifty.services import create_gift_request, record_event
from gifty.types import UTCDateTime

from conftest import ROOT


SQL_DIR = ROOT / "docs" / "database"


def reports(filename):
    source = (SQL_DIR / filename).read_text(encoding="utf-8")
    parts = re.split(r"^-- name: (\w+)\s*$", source, flags=re.MULTILINE)
    return {
        name: sa.text(sql).bindparams(
            *(sa.bindparam(key, type_=UTCDateTime()) for key in set(re.findall(r":(\w+)", sql)))
        )
        for name, sql in zip(parts[1::2], parts[2::2], strict=True)
    }


MVP_REPORTS = reports("analytics_queries.sql")
DAY = datetime(2026, 12, 1, tzinfo=timezone.utc)
PERIOD = {"period_start": DAY, "period_end": DAY + timedelta(days=1)}


def test_empty_metrics(migrated_db):
    expected = {"north_star": "north_star_pct", "gift_funnel": "end_to_end_pct",
                "recommendation_ctr": "ctr_pct"}
    for query, metric in expected.items():
        assert migrated_db.session.execute(MVP_REPORTS[query], PERIOD).mappings().one()[metric] is None
    status = migrated_db.session.execute(MVP_REPORTS["unavailable_at_mvp"]).mappings().all()
    assert len(status) == 5
    assert all(row["value"] is None and row["status"] == "insufficient_data" for row in status)


def test_ordered_funnel_and_deduplicated_ctrs(migrated_db):
    session = migrated_db.session
    user = User(email="ana@example.test", username="ana", created_at=DAY)
    user.set_password("analytics-test")
    first, second, chat = (UserSession(user=user, started_at=DAY) for _ in range(3))
    session.add_all([first, second, chat])
    session.flush()
    gift = create_gift_request(user_id=user.id, input_method="quiz")
    other_gift = create_gift_request(user_id=user.id, input_method="text")
    chat_gift = create_gift_request(user_id=user.id, input_method="text")
    session.flush()
    for i, (kind, offset, actor, request, rec) in enumerate((
        ("marketplace_outbound_clicked", 1, first, gift, 1),
        ("gift_search_started", 2, first, gift, None),
        ("product_clicked", 3, first, gift, 2),
        ("ideas_generated", 4, first, gift, None),
        ("product_viewed", 5, first, gift, 1),
        ("product_viewed", 6, first, gift, 1),
        ("product_viewed", 6, first, gift, 2),
        ("product_clicked", 7, first, gift, 1),
        ("product_clicked", 8, first, gift, 1),
        ("seller_checkout_clicked", 9, first, gift, 1),
        ("marketplace_outbound_clicked", 1, second, other_gift, 1),
        ("gift_search_started", 2, second, other_gift, None),
        ("product_viewed", 3, second, other_gift, 3),
    )):
        record_event(
            event_id=f"event-{i}", event_type=kind, user_id=user.id, session_id=actor.id,
            gift_request_id=request.id, occurred_at=DAY + timedelta(minutes=offset),
            entity_type="recommendation" if rec is not None else None, entity_id=rec,
        )
    for kind, offset in [("gift_search_started", 2), ("ideas_generated", 4)]:
        record_event(
            event_id=f"chat-{kind}", event_type=kind, user_id=user.id, session_id=chat.id,
            gift_request_id=chat_gift.id, occurred_at=DAY + timedelta(minutes=offset),
            entity_type="ai_conversation", entity_id=1,
        )
    session.commit()
    north_star = session.execute(MVP_REPORTS["north_star"], PERIOD).mappings().one()
    assert dict(north_star) == {"started_sessions": 2, "purchase_intent_sessions": 1, "north_star_pct": 50}
    funnel = session.execute(MVP_REPORTS["gift_funnel"], PERIOD).mappings().one()
    assert tuple(funnel.values()) == (2, 1, 1, 1, 1, 50)
    chat_funnel = session.execute(MVP_REPORTS["assistant_chat_funnel"], PERIOD).mappings().one()
    assert dict(chat_funnel) == {"started": 1, "generated": 1, "generation_pct": 100}
    ctr = session.execute(MVP_REPORTS["recommendation_ctr"], PERIOD).mappings().one()
    assert ctr["views"] == 3 and ctr["clicked_views"] == 1
    assert float(ctr["ctr_pct"]) == pytest.approx(100 / 3)
    feature = session.execute(MVP_REPORTS["feature_usage"], PERIOD).mappings().first()
    assert feature["event_type"] == "product_viewed" and feature["event_count"] == 4


def test_active_users_and_retention(migrated_db):
    session = migrated_db.session
    alice = User(email="a@example.test", username="alice", created_at=DAY)
    bob = User(email="b@example.test", username="bob", created_at=DAY)
    for user in (alice, bob):
        user.set_password("retention-test")
    session.add_all([
        UserSession(user=alice, started_at=DAY + timedelta(days=day))
        for day in (0, 1, 7, 30)
    ] + [
        UserSession(user=bob, started_at=DAY + timedelta(days=7)),
        UserSession(guest_id="random-guest-id", started_at=DAY + timedelta(days=30)),
    ])
    session.commit()
    params = {}
    for label, days in (("cohort", 0), ("d1", 1), ("d7", 7), ("d30", 30)):
        params[f"{label}_start"] = DAY + timedelta(days=days)
        params[f"{label}_end"] = DAY + timedelta(days=days + 1)
    as_of = params["d30_end"]
    result = session.execute(MVP_REPORTS["retention"], params | {"as_of": as_of}).one()
    assert tuple(result) == (2, 50, 100, 50)
    partial = session.execute(MVP_REPORTS["retention"], params | {"as_of": params["d7_start"]}).one()
    assert tuple(partial) == (2, 50, None, None)
    active = session.execute(MVP_REPORTS["active_users"], {
        "as_of": as_of, "dau_start": as_of - timedelta(days=1),
        "wau_start": as_of - timedelta(days=7), "mau_start": as_of - timedelta(days=30),
    }).one()
    assert tuple(active) == (1, 1, 2)
