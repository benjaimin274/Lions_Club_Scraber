import base64
from pathlib import Path
import time
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
import pytest


def _make_settings(**overrides):
    from backend.config import Settings

    defaults = {
        "ticket_numbers": [101, 202],
        "advent_year": 2026,
        "base_tag_url": "https://lionshorbsulz.de/tag/adventskalender/",
        "stop_url": "",
        "max_pages": 1,
        "request_timeout": 5.0,
        "app_password": "",
        "app_username": "",
        "cache_ttl_seconds": 600,
        "rate_limit_per_minute": 0,
        "trust_proxy_headers": False,
        "allowed_origins": ["http://localhost:5173"],
        "allowed_scrape_hosts": ("lionshorbsulz.de", "www.lionshorbsulz.de"),
        "enable_docs": False,
    }
    defaults.update(overrides)
    return Settings(**defaults)


def _basic_auth_header(username: str, password: str) -> dict[str, str]:
    token = base64.b64encode(f"{username}:{password}".encode("utf-8")).decode("ascii")
    return {"Authorization": f"Basic {token}"}


def _mock_http_response(
    status_code: int = 200,
    text: str = "",
    headers: dict[str, str] | None = None,
) -> MagicMock:
    resp = MagicMock()
    resp.status_code = status_code
    resp.text = text
    resp.headers = headers or {}
    return resp


def test_ttl_caching_prevents_redundant_upstream_scraping(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from backend.main import clear_scrape_cache, create_app

    clear_scrape_cache()
    now = [100.0]
    monkeypatch.setattr(time, "monotonic", lambda: now[0])

    calls = {"get_urls": 0, "scrape_day": 0, "scrape_all_days": 0}
    day1_url = "https://lionshorbsulz.de/2026/12/01/gewinnzahlen-1-dezember/"

    def fake_get_urls(**kwargs) -> list[str]:
        calls["get_urls"] += 1
        return [day1_url]

    def fake_scrape_day(url: str, **kwargs) -> dict:
        calls["scrape_day"] += 1
        return {
            "day": 1,
            "date": "01.12.2026",
            "title": "gewinnzahlen-1-dezember",
            "url": url,
            "status": "won",
            "wins": [
                {
                    "Datum": "01.12.2026",
                    "Sponsor": "Bäckerei",
                    "Gewinn": "Gutschein",
                    "Gewinnzahl": 101,
                }
            ],
            "text_matches": [],
            "text_fallback": False,
            "needs_review": False,
            "error": None,
        }

    def fake_scrape_all_days(settings) -> dict:
        calls["scrape_all_days"] += 1
        return {
            "year": settings.advent_year,
            "days": [],
            "wins": [],
            "needs_review": [],
        }

    monkeypatch.setattr("backend.main.get_urls", fake_get_urls)
    monkeypatch.setattr("backend.main.scrape_day", fake_scrape_day)
    monkeypatch.setattr("backend.main.scrape_all_days", fake_scrape_all_days)

    app = create_app(settings=_make_settings(cache_ttl_seconds=60))
    client = TestClient(app)

    cal1 = client.get("/api/calendar")
    cal2 = client.get("/api/calendar")
    assert cal1.status_code == 200
    assert cal2.status_code == 200
    assert cal1.json() == cal2.json()
    assert calls["get_urls"] == 1

    day_resp1 = client.get("/api/check/day/1")
    day_resp2 = client.get("/api/check/day/1")
    assert day_resp1.status_code == 200
    assert day_resp2.status_code == 200
    assert day_resp1.json() == day_resp2.json()
    assert calls["scrape_day"] == 1

    all_resp1 = client.get("/api/check/all")
    all_resp2 = client.get("/api/check/all")
    assert all_resp1.status_code == 200
    assert all_resp2.status_code == 200
    assert calls["scrape_all_days"] == 1

    # Advance past TTL -> cache entry expires and triggers re-scrape
    now[0] = 161.0
    cal3 = client.get("/api/calendar")
    assert cal3.status_code == 200
    assert calls["get_urls"] == 2

    # Manual cache clear forces re-scrape on subsequent requests
    clear_scrape_cache()
    assert client.get("/api/check/day/1").status_code == 200
    assert client.get("/api/check/all").status_code == 200
    assert calls["scrape_day"] == 2
    assert calls["scrape_all_days"] == 2


def test_rate_limiting_and_proxy_header_trust() -> None:
    from backend.main import create_app, reset_rate_limiter

    reset_rate_limiter()
    untrusted_app = create_app(
        settings=_make_settings(rate_limit_per_minute=2, trust_proxy_headers=False)
    )
    client = TestClient(untrusted_app)

    # Spoofed proxy headers must be ignored when trust_proxy_headers=False
    assert client.get("/api/config", headers={"CF-Connecting-IP": "1.1.1.1"}).status_code == 200
    assert client.get("/api/config", headers={"X-Forwarded-For": "2.2.2.2"}).status_code == 200

    limited = client.get("/api/config", headers={"CF-Connecting-IP": "3.3.3.3"})
    assert limited.status_code == 429
    assert int(limited.headers["Retry-After"]) >= 1
    assert isinstance(limited.json(), dict)

    # /api/health is exempt from rate limiting
    assert client.get("/api/health").status_code == 200

    # With trust_proxy_headers=True, distinct CF-Connecting-IP / X-Forwarded-For IPs have separate buckets
    reset_rate_limiter()
    trusted_app = create_app(
        settings=_make_settings(rate_limit_per_minute=2, trust_proxy_headers=True)
    )
    trusted_client = TestClient(trusted_app)

    assert trusted_client.get("/api/config", headers={"CF-Connecting-IP": "10.0.0.1"}).status_code == 200
    assert trusted_client.get("/api/config", headers={"CF-Connecting-IP": "10.0.0.1"}).status_code == 200
    assert trusted_client.get("/api/config", headers={"CF-Connecting-IP": "10.0.0.1"}).status_code == 429
    assert trusted_client.get("/api/config", headers={"CF-Connecting-IP": "10.0.0.2"}).status_code == 200

    assert (
        trusted_client.get(
            "/api/config", headers={"X-Forwarded-For": "10.0.0.3, 192.168.1.1"}
        ).status_code
        == 200
    )
    assert (
        trusted_client.get(
            "/api/config", headers={"X-Forwarded-For": "10.0.0.3, 192.168.1.2"}
        ).status_code
        == 200
    )
    assert (
        trusted_client.get(
            "/api/config", headers={"X-Forwarded-For": "10.0.0.3, 192.168.1.3"}
        ).status_code
        == 429
    )


def test_optional_basic_auth_and_public_health(tmp_path: Path) -> None:
    from backend.main import create_app

    dist_dir = tmp_path / "dist"
    dist_dir.mkdir()
    (dist_dir / "index.html").write_text("<html><body>Advent SPA</body></html>", encoding="utf-8")

    # 1. Empty APP_PASSWORD allows open access and never leaks auth fields
    open_client = TestClient(create_app(settings=_make_settings(app_password=""), dist_dir=dist_dir))
    open_cfg = open_client.get("/api/config")
    assert open_cfg.status_code == 200
    assert "app_password" not in open_cfg.json()
    assert "app_username" not in open_cfg.json()
    assert open_client.get("/").status_code == 200

    # 2. Non-empty APP_PASSWORD protects /api/* and / while keeping /api/health public
    pw_client = TestClient(
        create_app(settings=_make_settings(app_password="s3cr3t!value", app_username=""), dist_dir=dist_dir)
    )
    assert pw_client.get("/api/health").status_code == 200

    unauth_api = pw_client.get("/api/config")
    assert unauth_api.status_code == 401
    assert unauth_api.headers.get("www-authenticate", "").startswith("Basic")
    assert pw_client.get("/").status_code == 401
    assert pw_client.get("/api/config", headers=_basic_auth_header("any", "wrong")).status_code == 401

    authed_cfg = pw_client.get("/api/config", headers=_basic_auth_header("anyuser", "s3cr3t!value"))
    assert authed_cfg.status_code == 200
    assert "app_password" not in authed_cfg.json()
    assert "app_username" not in authed_cfg.json()
    assert pw_client.get("/", headers=_basic_auth_header("anyuser", "s3cr3t!value")).status_code == 200

    # 3. Non-empty APP_USERNAME also enforces matching username
    user_pw_client = TestClient(
        create_app(settings=_make_settings(app_password="secret", app_username="lions"), dist_dir=dist_dir)
    )
    assert user_pw_client.get("/api/config", headers=_basic_auth_header("other", "secret")).status_code == 401
    assert user_pw_client.get("/api/config", headers=_basic_auth_header("lions", "secret")).status_code == 200


def test_security_headers_and_strict_cors() -> None:
    from backend.main import create_app

    client = TestClient(
        create_app(settings=_make_settings(allowed_origins=["https://advent.example.com"]))
    )

    allowed_resp = client.get("/api/health", headers={"Origin": "https://advent.example.com"})
    assert allowed_resp.status_code == 200
    assert allowed_resp.headers.get("access-control-allow-origin") == "https://advent.example.com"
    assert allowed_resp.headers.get("x-content-type-options") == "nosniff"
    assert allowed_resp.headers.get("x-frame-options") == "DENY"
    assert allowed_resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"
    assert allowed_resp.headers.get("permissions-policy") == "camera=(), microphone=(), geolocation=()"
    assert allowed_resp.headers.get("x-robots-tag") == "noindex, nofollow"

    preflight_resp = client.options(
        "/api/config",
        headers={
            "Origin": "https://advent.example.com",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert preflight_resp.status_code in (200, 204)
    assert preflight_resp.headers.get("access-control-allow-origin") == "https://advent.example.com"

    disallowed_resp = client.get("/api/config", headers={"Origin": "https://evil.example.com"})
    assert disallowed_resp.status_code == 200
    assert "access-control-allow-origin" not in disallowed_resp.headers
    assert disallowed_resp.headers.get("x-content-type-options") == "nosniff"


def test_scraper_ssrf_scheme_and_hostname_allowlist() -> None:
    from backend.main import clear_scrape_cache, create_app
    from backend.scraper import (
        DEFAULT_ALLOWED_SCRAPE_HOSTS,
        UnsafeScrapeUrlError,
        extract_url,
        get_urls,
        scrape_day,
        validate_scrape_url,
    )

    assert issubclass(UnsafeScrapeUrlError, ValueError)
    assert "lionshorbsulz.de" in DEFAULT_ALLOWED_SCRAPE_HOSTS
    assert (
        validate_scrape_url("https://lionshorbsulz.de/tag/adventskalender/")
        == "https://lionshorbsulz.de/tag/adventskalender/"
    )

    bad_urls = [
        "http://lionshorbsulz.de/tag/adventskalender/",
        "https://user:pass@lionshorbsulz.de/tag/adventskalender/",
        "https://evil.example.com/2026/12/01/test/",
        "https://127.0.0.1/admin",
    ]
    for bad_url in bad_urls:
        with pytest.raises(UnsafeScrapeUrlError):
            validate_scrape_url(bad_url)

    session = MagicMock()
    with pytest.raises(UnsafeScrapeUrlError):
        get_urls("http://lionshorbsulz.de/tag/adventskalender/", "", session=session)
    with pytest.raises(UnsafeScrapeUrlError):
        scrape_day("https://evil.example.com/2026/12/01/test/", [101], session=session)
    session.get.assert_not_called()

    # Non-allowlisted <a href> entries inside HTML must be filtered out by extract_url
    mixed_html = """
    <html><body>
      <header class="entry-header"><a href="https://lionshorbsulz.de/2026/12/01/ok/">OK</a></header>
      <header class="entry-header"><a href="http://127.0.0.1/ssrf">Bad Scheme</a></header>
      <header class="entry-header"><a href="https://evil.example.com/2026/12/02/bad/">Bad Host</a></header>
    </body></html>
    """
    session_html = MagicMock()
    session_html.get.return_value = _mock_http_response(200, mixed_html)
    found: list[str] = []
    extract_url(found, "https://lionshorbsulz.de/tag/adventskalender/", session=session_html)
    assert found == ["https://lionshorbsulz.de/2026/12/01/ok/"]

    # FastAPI translates UnsafeScrapeUrlError into 502 Bad Gateway without traceback leaks
    clear_scrape_cache()
    bad_app = create_app(
        settings=_make_settings(base_tag_url="https://evil.example.com/tag/adventskalender/")
    )
    api_resp = TestClient(bad_app).get("/api/calendar")
    assert api_resp.status_code == 502
    assert "Traceback" not in api_resp.text


def test_scraper_redirect_allowlist_enforcement() -> None:
    from backend.scraper import UnsafeScrapeUrlError, get_urls, scrape_day

    # 3xx redirect to internal HTTP metadata IP must raise before following
    session_meta = MagicMock()
    session_meta.get.return_value = _mock_http_response(
        302, "", headers={"Location": "http://169.254.169.254/latest/meta-data/"}
    )
    with pytest.raises(UnsafeScrapeUrlError):
        scrape_day("https://lionshorbsulz.de/2026/12/01/test/", [101], session=session_meta)
    assert session_meta.get.call_count == 1

    # 3xx redirect to external disallowed host must raise before following
    session_ext = MagicMock()
    session_ext.get.return_value = _mock_http_response(
        301, "", headers={"Location": "https://evil.example.com/phish"}
    )
    with pytest.raises(UnsafeScrapeUrlError):
        get_urls("https://lionshorbsulz.de/tag/adventskalender/", "", max_pages=1, session=session_ext)
    assert session_ext.get.call_count == 1

    # Relative redirect staying on allowlisted HTTPS host should succeed
    table_html = """
    <html><body>
      <table class="has-fixed-layout">
        <tr><th>Sponsor</th><th>Gewinn</th><th>Gewinnzahl</th></tr>
        <tr><td>Bäckerei</td><td>Gutschein</td><td>101</td></tr>
      </table>
    </body></html>
    """
    session_ok = MagicMock()
    session_ok.get.side_effect = [
        _mock_http_response(302, "", headers={"Location": "/2026/12/01/canonical/"}),
        _mock_http_response(200, table_html),
    ]
    result = scrape_day("https://lionshorbsulz.de/2026/12/01/old/", [101], session=session_ok)
    assert session_ok.get.call_count == 2
    assert result["status"] == "won"
    assert result["wins"][0]["Gewinnzahl"] == 101


def test_spa_static_serving_and_openapi_docs_toggle(tmp_path: Path) -> None:
    from backend.main import create_app

    dist_dir = tmp_path / "dist"
    assets_dir = dist_dir / "assets"
    assets_dir.mkdir(parents=True)
    (dist_dir / "index.html").write_text("<html><body>Advent SPA</body></html>", encoding="utf-8")
    (assets_dir / "app.js").write_text("console.log('advent');", encoding="utf-8")
    (tmp_path / "secret.txt").write_text("TOP_SECRET", encoding="utf-8")

    # Docs disabled by default + SPA static serving
    spa_client = TestClient(
        create_app(settings=_make_settings(enable_docs=False), dist_dir=dist_dir)
    )
    assert spa_client.get("/docs").status_code == 404
    assert spa_client.get("/redoc").status_code == 404
    assert spa_client.get("/openapi.json").status_code == 404

    root_resp = spa_client.get("/")
    assert root_resp.status_code == 200
    assert "Advent SPA" in root_resp.text

    asset_resp = spa_client.get("/assets/app.js")
    assert asset_resp.status_code == 200
    assert "console.log('advent');" in asset_resp.text

    client_route = spa_client.get("/day/5")
    assert client_route.status_code == 200
    assert "Advent SPA" in client_route.text

    # Path traversal must never expose sibling files outside dist_dir
    for traversal_path in ("/../secret.txt", "/%2e%2e/secret.txt"):
        trav_resp = spa_client.get(traversal_path)
        assert "TOP_SECRET" not in trav_resp.text

    # Unknown /api/* routes must still return 404 JSON rather than SPA index.html
    unknown_api = spa_client.get("/api/does-not-exist")
    assert unknown_api.status_code == 404
    assert "application/json" in unknown_api.headers.get("content-type", "")
    assert "Advent SPA" not in unknown_api.text

    # Docs enabled when enable_docs=True
    docs_client = TestClient(
        create_app(settings=_make_settings(enable_docs=True), dist_dir=dist_dir)
    )
    assert docs_client.get("/docs").status_code == 200
    assert docs_client.get("/openapi.json").status_code == 200
