import pytest

from gifty import membership


@pytest.fixture
def room(database_app, migrated_db):
    client = database_app.test_client()

    def post(path, **data):
        return client.post("/api/" + path, headers={"X-Gifty": "1"}, json=data)

    post("register", email="shop@example.test", password="Pass1234", name="Аня",
         age="28", gender="woman", city="Москва", role="user")

    def profile():
        return client.get("/api/session").json["profile"]

    def action(route, **values):
        state = profile()
        return post("demo/" + route, owner=state["id"], version=state["version"], **values)

    return profile, post, action


def test_membership_clock(room, monkeypatch):
    profile, post, buy = room
    t = membership.now()
    monkeypatch.setattr(membership, "now", lambda: t)
    assert buy("tokens", count=3000).json["balance"] == 8000
    assert not profile()["extended"]
    assert buy("renew", key="detail").status_code == 400
    assert buy("plan", key="detail").json["balance"] == 9000
    assert post("demo/plan", owner=profile()["id"], key="detail", version=1).status_code == 409
    assert buy("renew", key="detail").json["balance"] == 9000
    m = profile()["membership"]
    assert m["until"] == t + 60 * membership.DAY and m["quests"] == 1
    assert m["santa"] == 10
    assert buy("quest", key="island").json["balance"] == 9000
    assert buy("quest", key="moon").json["balance"] == 8700
    t += 61 * membership.DAY
    assert not profile()["extended"] and profile()["membership"]["santa"] == 4
    assert buy("special", key="winter").json["membership"]["santa"] == 30
    assert buy("plan", key="master").json["membership"]["santa"] == 50
    assert buy("plan", key="detail").status_code == 400
    assert buy("watch", key="flowers-0").json["membership"]["watched"]["flowers-0"] == 4290
    assert buy("memory", key="add", name="Ира", notes="книги").status_code == 200
    assert len(profile()["membership"]["contacts"]) == 1


def test_anonymous_reservations(room, database_app):
    profile, post, buy = room
    p = profile()
    assert post("workspace", owner=p["id"], version=p["version"],
                workspace=p["workspace"] | {"wish": ["Книга", "Чай", "Лампа"]}).status_code == 200
    m = buy("share").json["membership"]
    friend = database_app.test_client()
    link = dict(owner=p["id"], share=m["share"])

    def request(**data):
        return friend.post("/api/shared-wishes", json={**link, **data}, headers={"X-Gifty": "1"})

    assert post("shared-wishes", **link).status_code == 403
    assert request(share="x" * 32).status_code == 404
    assert request().json.keys() == {"items"}
    a, b, c = m["keys"]
    receipt = request(item=a, secret=True).json["receipt"]
    assert request(item=a).status_code == 409
    assert request(item=b).status_code == 200
    assert request(item=c).status_code == 200
    assert request(item=a, cancel="wrong").status_code == 403
    assert profile()["membership"]["reserved"] == 3
    assert "reservations" not in profile()["membership"] and "membership" not in profile()["workspace"]
    assert buy("peek", key="one").json["balance"] == 4800
    assert buy("peek", key="all").json["balance"] == 4300
    assert buy("peek", key="all").status_code == 400
    assert buy("plan", key="master").json["membership"]["shown"] == [b, c]
    assert request(item=a, cancel=receipt).status_code == 200
    assert buy("unshare").status_code == 200
    assert request().status_code == 404
