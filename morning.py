"""PC를 켜면 현재 위치의 오늘 날씨를 알림으로 보여주는 스크립트."""

import asyncio
import math
import os
import time

import httpx
from win11toast import toast

from kma_weather import KMAClient
from kma_weather.places import PLACES

NAME = "준형"

# 위치를 못 찾았을 때 쓸 기본 위치
DEFAULT_CITY = "의정부"
DEFAULT_LAT, DEFAULT_LON = 37.7381, 127.0337


def distance_km(lat1, lon1, lat2, lon2) -> float:
    """두 좌표 사이의 거리(km)를 대략 계산한다."""
    dy = (lat2 - lat1) * 111
    dx = (lon2 - lon1) * 111 * math.cos(math.radians(lat1))
    return math.hypot(dx, dy)


def nearest_place_name(lat, lon, fallback: str) -> str:
    """places.py 목록에서 20km 안에 있는 가장 가까운 도시 이름을 고른다."""
    best_name, best_dist = fallback, 20.0
    for name, (plat, plon) in PLACES.items():
        d = distance_km(lat, lon, plat, plon)
        if d < best_dist:
            best_name, best_dist = name, d
    return best_name


def get_location() -> tuple[str, float, float]:
    """인터넷 주소(IP)로 현재 위치를 대략 알아낸다. 실패하면 기본 위치."""
    try:
        data = httpx.get("https://ipinfo.io/json", timeout=5).json()
        if data.get("country") != "KR":  # 기상청 예보는 한국만 된다
            raise ValueError("한국 밖 위치")
        lat, lon = map(float, data["loc"].split(","))
        city = nearest_place_name(lat, lon, fallback=data.get("city", "현재 위치"))
        return city, lat, lon
    except Exception:
        return DEFAULT_CITY, DEFAULT_LAT, DEFAULT_LON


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


def build_message(city, today, now_temp) -> tuple[str, str]:
    """알림에 들어갈 제목과 본문을 만든다."""
    emoji = weather_emoji(today.summary)
    title = f"안녕하세요 {NAME}님 👋"

    lines = [f"오늘 {city} 날씨는 {emoji} {today.summary}입니다."]
    if now_temp is not None:
        lines.append(f"지금 기온 {now_temp:.0f}℃")
    if today.min_temp is not None and today.max_temp is not None:
        lines.append(f"최저 {today.min_temp:.0f}℃ / 최고 {today.max_temp:.0f}℃")
    if today.umbrella:
        lines.append("☔ 우산 꼭 챙기세요!")
    else:
        lines.append("우산은 필요 없어요.")

    return title, "\n".join(lines)


async def get_weather(city, lat, lon):
    key = os.environ["KMA_SERVICE_KEY"]
    async with KMAClient(key) as kma:
        fc = await kma.forecast(lat, lon, name=city)
        now = await kma.nowcast(lat, lon, name=city)
        return fc.daily[0], now.temperature


def main():
    # PC를 막 켰을 때는 인터넷 연결이 늦을 수 있어서 몇 번 다시 시도한다.
    for attempt in range(5):
        try:
            city, lat, lon = get_location()
            today, now_temp = asyncio.run(get_weather(city, lat, lon))
            break
        except Exception:
            if attempt == 4:
                toast(f"안녕하세요 {NAME}님 👋", "날씨 정보를 가져오지 못했어요. 인터넷 연결을 확인해주세요.")
                return
            time.sleep(10)

    title, body = build_message(city, today, now_temp)
    toast(title, body)


if __name__ == "__main__":
    main()