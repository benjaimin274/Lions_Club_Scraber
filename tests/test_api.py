from unittest.mock import MagicMock

from fastapi.testclient import TestClient
import pytest
import requests


def _mock_response(text: str, status_code: int = 200) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text
    return resp


@pytest.fixture
def api_client(monkeypatch: pytest.MonkeyPatch) -> TestClient:
    monkeypatch.setenv("TICKET_NUMBERS", "101, 202")
    monkeypatch.setenv("ADVENT_YEAR", "2026")
    monkeypatch.setenv("BASE_TAG_URL", "https://lionshorbsulz.de/tag/adventskalender/")
    monkeypatch.setenv("STOP_URL", "")
    monkeypatch.setenv("MAX_PAGES", "1")

    from backend.main import app

    return TestClient(app)


def test_health_and_cors_headers(api_client: TestClient) -> None:
    response = api_client.get(
        "/api/health",
        headers={"Origin": "http://localhost:5173"},
    )
    assert response.status_code == 200
    assert response.json().get("status") == "ok"
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_config_returns_settings(api_client: TestClient) -> None:
    response = api_client.get("/api/config")
    assert response.status_code == 200
    data = response.json()
    assert data["advent_year"] == 2026
    assert data["ticket_numbers"] == [101, 202]


def test_calendar_returns_24_slots_when_no_posts_exist(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    empty_tag_html = "<html><body><p>Keine Beiträge</p></body></html>"
    monkeypatch.setattr(
        requests.Session,
        "get",
        lambda self, url, timeout=10: _mock_response(empty_tag_html),
    )

    response = api_client.get("/api/calendar")
    assert response.status_code == 200
    data = response.json()
    assert data["year"] == 2026
    assert len(data["days"]) == 24
    assert [slot["day"] for slot in data["days"]] == list(range(1, 25))


def test_calendar_ignores_non_december_posts(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tag_html = (
        "<html><body>"
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/11/02/verkaufsstart/">Nov 2</a></header>'
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/10/05/ankuendigung/">Oct 5</a></header>'
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/12/01/gewinnzahlen-1/">Dec 1</a></header>'
        "</body></html>"
    )
    monkeypatch.setattr(
        requests.Session,
        "get",
        lambda self, url, timeout=10: _mock_response(tag_html),
    )

    response = api_client.get("/api/calendar")
    assert response.status_code == 200
    days = {slot["day"]: slot for slot in response.json()["days"]}
    assert days[1]["available"] is True
    assert days[2]["available"] is False
    assert days[5]["available"] is False


def test_check_day_valid_and_out_of_range(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day1_url = "https://lionshorbsulz.de/2026/12/01/gewinnzahlen-1-dezember/"
    tag_html = (
        '<html><body><header class="entry-header">'
        f'<a href="{day1_url}">Tag 1</a>'
        "</header></body></html>"
    )
    day1_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Bäckerei</td><td>Gutschein 20€</td><td>101</td></tr>
      </table>
    </body></html>
    """

    def fake_get(self: requests.Session, url: str, timeout: float = 10) -> MagicMock:
        if "tag/adventskalender" in url:
            return _mock_response(tag_html)
        if url == day1_url:
            return _mock_response(day1_html)
        return _mock_response("", status_code=404)

    monkeypatch.setattr(requests.Session, "get", fake_get)

    ok_resp = api_client.get("/api/check/day/1")
    assert ok_resp.status_code == 200
    ok_data = ok_resp.json()
    assert ok_data["day"] == 1
    assert ok_data["status"] == "won"
    assert len(ok_data["wins"]) == 1
    assert ok_data["wins"][0]["Gewinnzahl"] == 101

    assert api_client.get("/api/check/day/0").status_code in (400, 422)
    assert api_client.get("/api/check/day/25").status_code in (400, 422)


def test_check_today_and_check_all_aggregate_wins_and_errors(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    day1_url = "https://lionshorbsulz.de/2026/12/01/gewinnzahlen-1-dezember/"
    day2_url = "https://lionshorbsulz.de/2026/12/02/gewinnzahlen-2-dezember/"
    tag_html = (
        "<html><body>"
        f'<header class="entry-header"><a href="{day1_url}">Tag 1</a></header>'
        f'<header class="entry-header"><a href="{day2_url}">Tag 2</a></header>'
        "</body></html>"
    )
    day1_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Café</td><td>Kaffee</td><td>202</td></tr>
      </table>
    </body></html>
    """
    day2_html = "<html><body><div class='entry-content'>Keine Tabelle vorhanden.</div></body></html>"

    def fake_get(self: requests.Session, url: str, timeout: float = 10) -> MagicMock:
        if "tag/adventskalender" in url:
            return _mock_response(tag_html)
        if url == day1_url:
            return _mock_response(day1_html)
        if url == day2_url:
            return _mock_response(day2_html)
        return _mock_response("", status_code=404)

    monkeypatch.setattr(requests.Session, "get", fake_get)

    all_resp = api_client.get("/api/check/all")
    assert all_resp.status_code == 200
    all_data = all_resp.json()
    assert all_data["year"] == 2026
    assert len(all_data["wins"]) == 1
    assert all_data["wins"][0]["Gewinnzahl"] == 202
    assert len(all_data["needs_review"]) == 1
    assert all_data["needs_review"][0]["day"] == 2

    today_resp = api_client.get("/api/check/today")
    assert today_resp.status_code == 200
    today_data = today_resp.json()
    assert "status" in today_data


def test_check_all_ignores_non_december_posts(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tag_html = (
        "<html><body>"
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/11/05/verkaufsstart/">Nov 5</a></header>'
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/10/25/ankuendigung/">Oct 25</a></header>'
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/02/02/gewinnerin/">Feb 2</a></header>'
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2025/12/01/vorjahr/">2025 Dec 1</a></header>'
        "</body></html>"
    )
    requested_urls: list[str] = []

    def fake_get(self: requests.Session, url: str, timeout: float = 10) -> MagicMock:
        requested_urls.append(url)
        if "tag/adventskalender" in url:
            return _mock_response(tag_html)
        return _mock_response("", status_code=404)

    monkeypatch.setattr(requests.Session, "get", fake_get)

    response = api_client.get("/api/check/all")
    assert response.status_code == 200
    assert response.json() == {
        "year": 2026,
        "days": [],
        "wins": [],
        "needs_review": [],
    }
    assert requested_urls == [
        "https://lionshorbsulz.de/tag/adventskalender/",
        "https://lionshorbsulz.de/2026/12/",
    ]


def test_api_discovers_untagged_december_post_via_monthly_archive(
    api_client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tag_html = (
        "<html><body>"
        '<header class="entry-header"><a href="https://lionshorbsulz.de/2026/11/05/verkaufsstart/">Nov 5</a></header>'
        "</body></html>"
    )
    day1_url = "https://lionshorbsulz.de/2026/12/01/das-erste-tuerchen-ist-offen-1-dezember-2026/"
    dec_html = (
        "<html><body>"
        f'<header class="entry-header"><a href="{day1_url}">Türchen 1</a></header>'
        "</body></html>"
    )
    day1_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Café</td><td>Kuchen</td><td>101</td></tr>
      </table>
    </body></html>
    """

    def fake_get(self: requests.Session, url: str, timeout: float = 10) -> MagicMock:
        if url == "https://lionshorbsulz.de/tag/adventskalender/":
            return _mock_response(tag_html)
        if url == "https://lionshorbsulz.de/2026/12/":
            return _mock_response(dec_html)
        if url == day1_url:
            return _mock_response(day1_html)
        return _mock_response("", status_code=404)

    monkeypatch.setattr(requests.Session, "get", fake_get)

    cal_resp = api_client.get("/api/calendar")
    assert cal_resp.status_code == 200
    days = {slot["day"]: slot for slot in cal_resp.json()["days"]}
    assert days[1]["available"] is True
    assert days[1]["url"] == day1_url

    day_resp = api_client.get("/api/check/day/1")
    assert day_resp.status_code == 200
    assert day_resp.json()["status"] == "won"
    assert day_resp.json()["wins"][0]["Gewinnzahl"] == 101

    all_resp = api_client.get("/api/check/all")
    assert all_resp.status_code == 200
    assert len(all_resp.json()["wins"]) == 1
    assert all_resp.json()["wins"][0]["Gewinnzahl"] == 101
