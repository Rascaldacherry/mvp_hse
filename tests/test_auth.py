from gifty.models import User


def test_room_at_root(database_app):
    client = database_app.test_client()
    assert 'id="room"' in client.get("/").text
    for path in ("/scene.js", "/app.js", "/style.css", "/interior.png"):
        assert client.get(path).status_code == 200


def test_registration_and_session(database_app, migrated_db):
    client = database_app.test_client()
    headers = {"X-Gifty": "1"}
    fields = dict(email="New@example.test", password="Pass1234", name="Аня",
                  age="28", gender="woman", city="Москва", role="user")
    assert client.post("/api/register", json=fields).status_code == 403
    for invalid in ({"age": "0"}, {"role": "admin"}, {"password": "Pass123"}):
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


def test_mail_and_workspace(database_app, migrated_db):
    client = database_app.test_client()
    fields = dict(email="user@example.test", password="Pass1234", name="Аня",
                  age="28", gender="woman", city="Москва", role="user")

    def post(action, **data):
        return client.post("/api/" + action, headers={"X-Gifty": "1"}, json=data)

    def code():
        return database_app.extensions["outbox"][-1][1]

    email = fields["email"]
    owner = post("register", **fields).json["profile"]["id"]
    assert post("verify", email=email, code="wrong").status_code == 400
    assert post("verify", email=email, code=code()).json["profile"]["verified"]
    assert post("verify", email=email, code=code()).status_code == 400
    assert post("edit", name="Ира", city="Омск", age="29").json["profile"]["city"] == "Омск"
    workspace = dict(wish=["Книга"], saved=["coffee"], cart=[], history=[], tokens=4)
    assert post("workspace", owner=owner+1, version=0, workspace=workspace).status_code == 409
    assert post("workspace", owner=owner, version=0, workspace=workspace).json["version"] == 1
    assert post("workspace", owner=owner, version=0, workspace=workspace).status_code == 409
    assert post("forgot", email=email).status_code == 200
    assert post("reset", email=email, code=code(), password="changed1").status_code == 200
    assert client.get("/api/session").json["profile"] is None
    assert post("reset", email=email, code=code(), password="changed2").status_code == 400
    assert post("login", email=email, password=fields["password"]).status_code == 401
    assert post("login", email=email, password="changed1").json["profile"]["workspace"] == workspace
    new = "other@example.test"
    assert post("send", email=new, current="changed1").status_code == 200
    assert post("verify", email=new, current="changed1", code=code()).json["profile"]["email"] == new
    assert post("password", current="changed1", password="changed2").status_code == 200
    assert post("login", email=new, password="changed2").status_code == 200


def test_demo_payments(database_app, migrated_db):
    client = database_app.test_client()
    headers = {"X-Gifty": "1"}

    def post(path, **data):
        return client.post("/api/"+path, headers=headers, json=data)

    fields = dict(email="seller@example.test", password="Pass1234", name="Аня",
                  age="28", gender="woman", city="Москва", role="seller")
    key = "a"*32
    assert post("demo/order", key=key, lines={"flowers-0": 2, "cakes-0": 1}).status_code == 200
    assert post("demo/promote", item="flowers-1").status_code == 401
    assert post("demo/complete", key=key).status_code == 200
    assert post("demo/complete", key=key).status_code == 200
    profile = post("register", **fields).json["profile"]
    uid = profile["id"]
    assert profile["workspace"]["tokens"] == 5
    assert post("demo/tokens", owner=uid, count=10, version=0).json["balance"] == 15
    assert post("demo/tokens", owner=uid, count=10, version=0).status_code == 409
    assert post("demo/tokens", owner=uid, count=1, version=1).status_code == 400
    assert post("workspace", owner=uid, version=1,
                workspace=profile["workspace"] | {"tokens": 1000}).status_code == 400
    assert post("demo/promote", owner=uid, item="flowers-1").status_code == 200
    assert post("demo/promote", owner=uid, item="flowers-1").status_code == 409
    dashboard = client.get("/api/demo").json
    assert "flowers-1" in dashboard["promotions"]
    assert dashboard["sales"] == {"flowers": 8580, "cakes": 2790}
    assert dashboard["rate"] == 10
