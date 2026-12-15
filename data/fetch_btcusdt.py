"""Загрузка дневных свечей BTC/USDT с биржи Binance в data/BTCUSDT_1d.csv.

Запуск из корня репозитория:

    uv run python data/fetch_btcusdt.py                   # по последние завершённые сутки UTC
    uv run python data/fetch_btcusdt.py --end 2026-12-14  # по указанную дату включительно

Значения сохраняются в том виде, в котором их отдаёт API, без обработки и заполнения пропусков.
Описание полей: https://developers.binance.com/docs/binance-spot-api-docs/rest-api/market-data-endpoints
"""

import argparse
import csv
import json
import time
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

URL = "https://api.binance.com/api/v3/klines"
OUT = Path(__file__).with_name("BTCUSDT_1d.csv")
DAY_MS = 86_400_000
LIMIT = 1000  # наибольшее число свечей в одном ответе
FIELDS = [
    "open_time",  # начало суток UTC, мс
    "open",
    "high",
    "low",
    "close",
    "volume",  # объём в BTC
    "close_time",  # конец суток UTC, мс
    "quote_volume",  # объём в USDT
    "trades",
    "taker_buy_base",
    "taker_buy_quote",
]


def to_ms(day):
    return int(datetime(day.year, day.month, day.day, tzinfo=UTC).timestamp() * 1000)


def fetch(end):
    """Все дневные свечи от начала торгов до даты end включительно."""
    rows, start, last_open = [], 0, to_ms(end)
    while start <= last_open:
        query = {"symbol": "BTCUSDT", "interval": "1d", "startTime": start, "endTime": last_open, "limit": LIMIT}
        with urlopen(f"{URL}?{urlencode(query)}", timeout=30) as response:
            page = json.load(response)
        if not page:
            break
        rows += [candle[: len(FIELDS)] for candle in page]
        start = page[-1][0] + DAY_MS
        time.sleep(0.2)
    return rows


def main():
    yesterday = datetime.now(UTC).date() - timedelta(days=1)
    parser = argparse.ArgumentParser(description="Дневные свечи BTC/USDT, Binance")
    parser.add_argument("--end", type=date.fromisoformat, default=yesterday, help="последний день, ГГГГ-ММ-ДД (UTC)")
    end = parser.parse_args().end
    if end > yesterday:
        parser.error(f"сутки {end} ещё не завершены; последние завершённые сутки UTC — {yesterday}")

    rows = fetch(end)
    if not rows or rows[-1][0] != to_ms(end):
        raise SystemExit(f"в ответе нет свечи за {end}, файл не изменён")
    with OUT.open("w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(rows)
    print(f"{OUT.name}: {len(rows)} свечей по {end} включительно")


if __name__ == "__main__":
    main()
