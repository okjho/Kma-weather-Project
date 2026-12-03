import asyncio
import os

from kma_weather import KMAClient


async def main():
    key = os.environ["KMA_SERVICE_KEY"]
    async with KMAClient(key) as kma:
        fc = await kma.forecast(37.7381, 127.0337, name="의정부")

        for day in fc.daily:
            print(f"(day.date) 최저 {day.min_temp}℃ / 최고 {day.max_temp}℃")


asyncio.run(main())