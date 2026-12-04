"""PC를 현재 위치의 날씨를 실시간으로 알려주는 프로젝트 오픈 API kEY 필요 없이 Render 서버로"""
import math
import time

import httpx
from win11toast import toast
NAME = "준형"

SERVER = "https://kma-weather-project.onrender.com"

#처음 알림 나올 때 쓸 이름 비어있을 시 임티만 나옴 # 
NAME = "나그네"

DEFAULT_CITY = "서울"
DEFAULT_LAT, DEFAULT_LON = "37.5665, 126.9780"

#내 서버에 요청해서 JSON을 받는다#
def fetch_json(path: str, params: dict | None = None):

    resp = httpx.get(SERVER + path, params=params, timeout=90)
    resp.raise_for_status()
    return resp.json()

