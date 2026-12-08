"""PC를 현재 위치의 날씨를 실시간으로 알려주는 프로젝트 오픈 API kEY 필요 없이 Render 서버로"""
import math
import os
import time
import traceback
from pathlib import Path

import httpx
from win11toast import toast
NAME = ""  # main()에서 설정 파일을 읽어 채운다

# 사용자 이름은 %APPDATA%\morning\name.txt 에 저장한다. (메모장으로 열어서 바꿀 수 있다)
CONFIG_DIR = Path(os.environ.get("APPDATA", Path.home())) / "morning"
NAME_FILE = CONFIG_DIR / "name.txt"
LOG_FILE = CONFIG_DIR / "error.log"

# 윈도우 알림은 "보내는 앱 ID(AUMID)"가 등록돼 있어야 뜬다.
# win11toast 기본값은 "Python"인데, 파이썬이 설치되지 않은 PC에는 그 ID가 없어서 알림이 조용히 사라진다.
# 그래서 우리 앱 ID를 사용자 레지스트리(HKCU)에 직접 등록하고 그 ID로 알림을 보낸다.
APP_ID = "KmaWeather.Morning"
APP_DISPLAY_NAME = "morning 날씨 알림"

SERVER = "https://kma-weather-project.onrender.com"

DEFAULT_CITY = "서울"
DEFAULT_LAT, DEFAULT_LON = 37.5665, 126.9780

#내 서버에 요청해서 JSON을 받는다#
def fetch_json(path: str, params: dict | None = None):

    resp = httpx.get(SERVER + path, params=params, timeout=90)
    resp.raise_for_status()
    return resp.json()

def distance_km(lat1, lon1, lat2, lon2) -> float:
    """두 좌표 사이의 거리(km)를 대략 계산한다."""
    dy = (lat2 - lat1) * 111
    dx = (lon2 - lon1) * 111 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy)


def nearest_place_name(lat, lon, places: dict, fallback: str) -> str:
    """서버의 도시 목록에서 20km 안에 있는 가장 가까운 도시 이름을 고른다."""
    best_name, best_dist = fallback, 20.0
    for name, (plat, plon) in places.items():
        d = distance_km(lat, lon, plat, plon)
        if d < best_dist:
            best_name, best_dist = name, d
    return best_name


def get_location() -> tuple[float, float, str | None]:
    """인터넷 주소(IP)로 현재 위치를 대략 알아낸다. 실패하면 기본 위치."""
    try:
        data = httpx.get("https://ipinfo.io/json", timeout=5).json()
        if data.get("country") != "KR":  # 기상청 예보는 한국만 된다
            raise ValueError("한국 밖 위치")
        lat, lon = map(float, data["loc"].split(","))
        return lat, lon, data.get("city")
    except Exception:
        return DEFAULT_LAT, DEFAULT_LON, None


def get_weather(lat, lon):
    """내 서버에서 오늘 요약, 지금 기온, 도시 목록을 받아온다."""
    forecast = fetch_json("/forecast", {"lat": lat, "lon": lon, "hours": 1})
    today = forecast["daily"][0]

    try:
        now_temp = fetch_json("/now", {"lat": lat, "lon": lon})["temperature"]
    except Exception:
        now_temp = None  # 지금 기온은 없어도 알림은 띄운다

    try:
        places = fetch_json("/cities")
    except Exception:
        places = {}

    return today, now_temp, places


def weather_emoji(summary: str) -> str:
    """날씨 요약 글자를 보고 어울리는 이모지를 고른다."""
    if "눈" in summary:
        return "❄️"
    if "소나기" in summary:
        return "🌦️"
    if "비" in summary:
        return "🌧️"
    if "흐림" in summary:
        return "☁️"
    if "구름" in summary:
        return "⛅"
    return "☀️"


def ask_name() -> str:
    """처음 실행할 때 이름을 물어보는 창을 띄운다. 취소하면 빈 문자열."""
    try:
        import tkinter as tk
        from tkinter import simpledialog

        root = tk.Tk()
        root.withdraw()
        root.attributes("-topmost", True)
        name = simpledialog.askstring(
            "morning 날씨 알림",
            "알림에서 불러드릴 이름을 입력해주세요.\n(나중에 바꾸려면 %APPDATA%\\morning\\name.txt 를 고치면 됩니다)",
            parent=root,
        )
        root.destroy()
        return (name or "").strip()
    except Exception:
        return ""


def load_name(path: Path = NAME_FILE, ask=ask_name) -> str:
    """저장된 이름을 읽는다. 처음이면 물어보고 저장한다."""
    try:
        return path.read_text(encoding="utf-8").strip()
    except FileNotFoundError:
        pass
    except Exception:
        return ""
    name = ask()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(name, encoding="utf-8")  # 취소해도 빈 파일을 만들어서 다시 묻지 않는다
    except Exception:
        pass
    return name


def register_app_id() -> None:
    """알림 보낼 앱 ID를 HKCU\\Software\\Classes\\AppUserModelId 아래에 등록한다 (관리자 권한 불필요)."""
    import winreg

    key_path = rf"Software\Classes\AppUserModelId\{APP_ID}"
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, key_path) as key:
        winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, APP_DISPLAY_NAME)


def notify(title: str, body: str) -> None:
    """윈도우 알림을 띄운다."""
    try:
        register_app_id()
        toast(title, body, app_id=APP_ID)
    except Exception:
        log_error()
        toast(title, body)  # 등록에 실패하면 예전 방식으로라도 시도


def log_error() -> None:
    """콘솔 창이 없는 exe라 오류가 안 보이므로 %APPDATA%\\morning\\error.log 에 남긴다."""
    try:
        LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(time.strftime("[%Y-%m-%d %H:%M:%S]\n") + traceback.format_exc() + "\n")
    except Exception:
        pass


def greeting() -> str:
    return f"안녕하세요 {NAME}님 👋" if NAME else "안녕하세요 👋"


def build_message(city, today: dict, now_temp) -> tuple[str, str]:
    """알림에 들어갈 제목과 본문을 만든다."""
    summary = today["summary"]
    lines = [f"오늘 {city} 날씨는 {weather_emoji(summary)} {summary}입니다."]
    if now_temp is not None:
        lines.append(f"지금 기온 {now_temp:.0f}℃")
    if today["min_temp"] is not None and today["max_temp"] is not None:
        lines.append(f"최저 {today['min_temp']:.0f}℃ / 최고 {today['max_temp']:.0f}℃")
    if today["umbrella"]:
        lines.append("☔ 우산 꼭 챙기세요!")
    else:
        lines.append("우산은 필요 없어요.")
    return greeting(), "\n".join(lines)


def run():
    global NAME
    NAME = load_name()

    # PC를 막 켰을 때는 인터넷 연결이 늦을 수 있어서 몇 번 다시 시도한다.
    for attempt in range(5):
        try:
            lat, lon, ip_city = get_location()
            today, now_temp, places = get_weather(lat, lon)
            break
        except Exception:
            if attempt == 4:
                log_error()
                notify(greeting(), "날씨 정보를 가져오지 못했어요. 인터넷 연결을 확인해주세요.")
                return
            time.sleep(10)

    city = nearest_place_name(lat, lon, places, fallback=ip_city or DEFAULT_CITY)
    title, body = build_message(city, today, now_temp)
    notify(title, body)


def main():
    try:
        run()
    except Exception:
        log_error()


if __name__ == "__main__":
    main()