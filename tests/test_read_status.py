from tools import read_status

from .conftest import PASSWORD, USER, FakeVemer


def test_only_reads_hides_secrets_and_recovers_session(monkeypatch, capsys):
    """The app logs in before every read and invalidates the session of the script."""
    fake = FakeVemer()
    fake.statuses[1] |= {"cdSSID": "secret-network", "cdMACAddress": "secret-mac"}
    calls = []

    def post(path, payload):
        name = path.rsplit("/", 1)[-1]
        calls.append(name)
        return fake.reply(name, payload)

    monkeypatch.setattr(read_status, "post", post)

    def answer(_=""):
        fake.expire()
        return USER

    monkeypatch.setattr("builtins.input", answer)
    monkeypatch.setattr("getpass.getpass", lambda: PASSWORD)
    read_status.main()

    output = capsys.readouterr().out
    assert output.count('"cdStatoUser": 1') == len(read_status.STEPS)
    assert calls.count("Login") == 1 + len(read_status.STEPS)
    for secret in (USER, PASSWORD, fake.token, "Home 1", "secret"):
        assert secret not in output
    assert set(calls) == {"Login", "GetMithosListV3", "GetStatus", "GetMithosSettings"}


def test_programs_without_names(monkeypatch, capsys):
    fake = FakeVemer()
    monkeypatch.setattr(
        read_status, "post", lambda path, data: fake.reply(path.split("/")[-1], data)
    )
    monkeypatch.setattr("builtins.input", lambda _="": USER)
    monkeypatch.setattr("getpass.getpass", lambda: PASSWORD)
    read_status.main(["programs"])

    output = capsys.readouterr().out
    assert "day 1: 0+0=T1 1+0=T1" in output
    assert '"vlTWinterT2": 18.5' in output
    for secret in (USER, PASSWORD, fake.token, "Work"):
        assert secret not in output


def test_details_show_holidays_without_secrets(monkeypatch, capsys):
    fake = FakeVemer()
    fake.statuses[1] |= {"cdSSID": "secret-network", "flVacanza": False}
    calls = []

    def post(path, payload):
        name = path.rsplit("/", 1)[-1]
        calls.append(name)
        if name == "ViewYearHolidays":
            return {"StatusCode": 0, "Dates": ["holiday-anno"]}
        if name == "ViewMonthHolidays" and payload["Month"] == 1:
            return {"StatusCode": 0, "Dates": [f"holiday-{payload['Year']}"]}
        return fake.reply(name, payload)

    monkeypatch.setattr(read_status, "post", post)
    monkeypatch.setattr("builtins.input", lambda _="": USER)
    monkeypatch.setattr("getpass.getpass", lambda: PASSWORD)
    read_status.main(["details"])

    output = capsys.readouterr().out
    assert "holiday-anno" in output
    assert "holiday-20" in output
    assert '"flVacanza": false' in output
    assert calls.count("ViewMonthHolidays") == 12
    assert not [name for name in calls if name.startswith(("Save", "Set", "Delete"))]
    for secret in (USER, PASSWORD, fake.token, "Home 1", "secret"):
        assert secret not in output
