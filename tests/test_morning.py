"""morning.py 테스트.

인터넷, 윈도우 알림 없이 morning.py의 부품 함수들이 맞게 동작하는지 검사한다.
"""

import sys
import types
from pathlib import Path

import pytest

# 1) win11toast는 윈도우 전용이라 GitHub Actions(리눅스)에는 없다.
#    morning.py를 불러오기 전에 "가짜 win11toast"를 끼워 넣는다.
sys.modules.setdefault("win11toast", types.SimpleNamespace(toast=lambda *a, **k: None))

# 2) morning.py는 tests 폴더 바깥(프로젝트 맨 위)에 있어서 그 위치를 찾을 수 있게 알려준다.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import morning  # noqa: E402


# ---------------------------------------------------------------- 이모지

@pytest.mark.parametrize(
    "summary, expected",
    [
        ("맑음", "☀️"),
        ("구름많음", "⛅"),
        ("흐림", "☁️"),
        ("비 (14~17시)", "🌧️"),
        ("소나기 (15시)", "🌦️"),
        ("눈 (3~6시)", "❄️"),
        ("비/눈 (9시)", "❄️"),  # 눈이 섞이면 눈 우선
    ],
)
def test_weather_emoji(summary, expected):
    assert morning.weather_emoji(summary) == expected


# ---------------------------------------------------------------- 거리·도시

def test_distance_same_point_is_zero():
    assert morning.distance_km(37.5, 127.0, 37.5, 127.0) == 0


def test_distance_seoul_to_uijeongbu_is_about_20km():
    d = morning.distance_km(37.5665, 126.9780, 37.7381, 127.0337)
    assert 15 < d < 25


PLACES = {"서울": [37.5665, 126.9780], "의정부": [37.7381, 127.0337]}


def test_nearest_place_picks_closest_city():
    assert morning.nearest_place_name(37.74, 127.04, PLACES, fallback="X") == "의정부"


def test_nearest_place_uses_fallback_when_far():
    # 대전 근처는 목록의 어느 도시와도 20km 넘게 떨어져 있다
    assert morning.nearest_place_name(36.35, 127.38, PLACES, fallback="대전") == "대전"


def test_nearest_place_with_empty_list():
    assert morning.nearest_place_name(37.5, 127.0, {}, fallback="서울") == "서울"


# ---------------------------------------------------------------- 인사·메시지

def test_greeting_with_name(monkeypatch):
    monkeypatch.setattr(morning, "NAME", "준형")
    assert morning.greeting() == "안녕하세요 준형님 👋"


def test_greeting_without_name(monkeypatch):
    monkeypatch.setattr(morning, "NAME", "")
    assert morning.greeting() == "안녕하세요 👋"


def make_today(**overrides):
    today = {"summary": "맑음", "min_temp": -2.0, "max_temp": 7.4, "umbrella": False}
    today.update(overrides)
    return today


def test_message_basic():
    _, body = morning.build_message("의정부", make_today(), now_temp=1.6)
    assert "오늘 의정부 날씨는 ☀️ 맑음입니다." in body
    assert "지금 기온 2℃" in body
    assert "최저 -2℃ / 최고 7℃" in body
    assert "우산은 필요 없어요." in body


def test_message_umbrella():
    _, body = morning.build_message("서울", make_today(summary="비 (14~17시)", umbrella=True), 5)
    assert "🌧️" in body
    assert "☔ 우산 꼭 챙기세요!" in body


def test_message_without_now_temp():
    _, body = morning.build_message("서울", make_today(), now_temp=None)
    assert "지금 기온" not in body


def test_message_without_min_max():
    _, body = morning.build_message("서울", make_today(min_temp=None, max_temp=None), 3)
    assert "최저" not in body


# ---------------------------------------------------------------- 위치 실패 대비

def test_get_location_falls_back_when_offline(monkeypatch):
    def offline(*args, **kwargs):
        raise OSError("인터넷 끊김")

    monkeypatch.setattr(morning.httpx, "get", offline)
    lat, lon, city = morning.get_location()
    assert (lat, lon, city) == (morning.DEFAULT_LAT, morning.DEFAULT_LON, None)


def test_get_location_falls_back_outside_korea(monkeypatch):
    class FakeResponse:
        def json(self):
            return {"country": "US", "loc": "37.4,-122.0", "city": "Palo Alto"}

    monkeypatch.setattr(morning.httpx, "get", lambda *a, **k: FakeResponse())
    assert morning.get_location()[2] is None


# ---------------------------------------------------------------- 전체 흐름

def test_main_shows_notification(monkeypatch):
    shown = []
    monkeypatch.setattr(morning, "toast", lambda title, body: shown.append((title, body)))
    monkeypatch.setattr(morning, "get_location", lambda: (37.74, 127.04, "Uijeongbu-si"))
    monkeypatch.setattr(morning, "get_weather", lambda lat, lon: (make_today(), 3.0, PLACES))

    morning.main()

    assert len(shown) == 1
    title, body = shown[0]
    assert "안녕하세요" in title
    assert "의정부" in body

# ---------------------------------------------------------------- 이름 설정

def test_load_name_reads_saved_file(tmp_path):
    f = tmp_path / "name.txt"
    f.write_text("  준형 \n", encoding="utf-8")
    assert morning.load_name(f, ask=lambda: pytest.fail("묻지 않아야 함")) == "준형"


def test_load_name_asks_once_and_saves(tmp_path):
    f = tmp_path / "morning" / "name.txt"
    assert morning.load_name(f, ask=lambda: "민지") == "민지"
    assert f.read_text(encoding="utf-8") == "민지"
    assert morning.load_name(f, ask=lambda: pytest.fail("다시 묻지 않아야 함")) == "민지"


def test_load_name_cancel_saves_empty(tmp_path):
    f = tmp_path / "name.txt"
    assert morning.load_name(f, ask=lambda: "") == ""
    assert morning.load_name(f, ask=lambda: pytest.fail("다시 묻지 않아야 함")) == ""
