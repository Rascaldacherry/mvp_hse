from gifty.models import User


def test_room_at_root(database_app):
    client = database_app.test_client()
    assert 'id="room"' in client.get("/").text
    for path in ("/scene.js", "/app.js", "/style.css", "/interior.png"):
        assert client.get(path).status_code == 200


def test_registration_and_session(database_app, migrated_db):
    client = database_app.test_client()
    headers = {"X-Gifty": "1"}
    fields = dict(email="New@example.test", password="example-pass-123", name="Аня",
                  age="28", gender="woman", city="Москва", role="user")
    assert client.post("/api/register", json=fields).status_code == 403
    for invalid in ({"age": "0"}, {"role": "admin"}, {"password": "short"}):
        assert client.post("/api/register", headers=headers, json=fields | invalid).status_code == 400
    response = client.post("/api/register", headers=headers, json=fields)
    assert response.json["profile"]["age"] == 28
    assert "HttpOnly" in response.headers["Set-Cookie"]
    user = User.query.filter_by(email="new@example.test").one()
    assert user.password_hash != fields["password"] and user.check_password(fields["password"])
    assert client.post("/api/register", headers=headers, json=fields).status_code == 409
    assert client.post("/api/gender", headers=headers, json={"gender": "man"}).status_code == 200
    old = client.get_cookie("gifty_session").value
    client.post("/api/logout", headers=headers, json={})
    client.set_cookie("gifty_session", old)
    assert client.get("/api/session").json["profile"] is None
    assert client.post("/api/gender", headers=headers, json={"gender": "woman"}).status_code == 401
    credentials = {"email": fields["email"], "password": "incorrect"}
    assert client.post("/api/login", headers=headers, json=credentials).status_code == 401
    credentials["password"] = fields["password"]
    assert client.post("/api/login", headers=headers, json=credentials).json["profile"]["gender"] == "man"
    assert client.get("/api/session").json["profile"]["name"] == "Аня"
