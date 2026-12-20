"""Live information and map links for explicit user requests."""
import json
import os
import re
from urllib.parse import urlencode
from xml.etree import ElementTree

import requests

from riko import web

_COINS = {"bitcoin": "bitcoin", "btc": "bitcoin", "ethereum": "ethereum",
          "eth": "ethereum", "solana": "solana", "dogecoin": "dogecoin"}
_STOCKS = {"apple": "AAPL", "tesla": "TSLA", "nvidia": "NVDA", "microsoft": "MSFT"}
_CONDITIONS = {0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
              45: "foggy", 48: "foggy", 51: "drizzle", 53: "drizzle", 55: "drizzle",
              61: "light rain", 63: "rain", 65: "heavy rain", 71: "light snow",
              73: "snow", 75: "heavy snow", 80: "rain showers", 81: "rain showers",
              82: "heavy showers", 95: "thunderstorms", 96: "thunderstorms", 99: "thunderstorms"}


def _json(url, **params):
    response = requests.get(url, params=params, timeout=7)
    response.raise_for_status()
    return response.json()


def _city_from_connection():
    return _json("https://ipinfo.io/json").get("city")


def _geocode(city):
    cities = _json("https://geocoding-api.open-meteo.com/v1/search", name=city, count=1).get("results", [])
    return cities[0] if cities else None


def _weather(city):
    place = _geocode(city)
    if not place:
        return "I couldn't find that city, senpai."
    forecast = _json("https://api.open-meteo.com/v1/forecast",
                     latitude=place["latitude"], longitude=place["longitude"], timezone="auto",
                     current="temperature_2m,apparent_temperature,relative_humidity_2m,wind_speed_10m,weather_code")
    c = forecast["current"]
    description = _CONDITIONS.get(c["weather_code"], "variable conditions")
    print(f'Weather source: Open-Meteo | {place["name"]}, {place.get("country", "")} | {c["time"]} local')
    return (f"In {place['name']} it's {description} and {c['temperature_2m']:g} degrees Celsius. "
            f"It feels like {c['apparent_temperature']:g}, with {c['relative_humidity_2m']} percent humidity "
            f"and wind at {c['wind_speed_10m']:g} kilometers per hour.")


def _travel(origin, destination):
    places = [_geocode(origin), _geocode(destination)]
    if not all(places):
        return "I couldn't locate both cities. Try including the state or country, senpai."
    coordinates = ";".join(f"{float(p['longitude']):.6f},{float(p['latitude']):.6f}" for p in places)
    routes = _json("https://router.project-osrm.org/route/v1/driving/" + coordinates, overview="false").get("routes")
    if not routes:
        return "The routing service didn't find a driving route, senpai."
    route = routes[0]
    hours, minutes = divmod(round(route["duration"] / 60), 60)
    minutes_text = f"{minutes} {'minute' if minutes == 1 else 'minutes'}"
    duration = f"{hours} {'hour' if hours == 1 else 'hours'} and {minutes_text}" if hours else minutes_text
    return (f"{places[0]['name']} to {places[1]['name']} is about {route['distance']/1000:,.1f} kilometers "
            f"by road, with an estimated drive of {duration} without live traffic.")


def _rsi(values):
    changes = [b - a for a, b in zip(values, values[1:])]
    gains = [max(change, 0) for change in changes]
    losses = [max(-change, 0) for change in changes]
    gain, loss = sum(gains[:14]) / 14, sum(losses[:14]) / 14
    for up, down in zip(gains[14:], losses[14:]):
        gain, loss = (gain * 13 + up) / 14, (loss * 13 + down) / 14
    return 100 - 100 / (1 + gain / loss) if loss else 100 if gain else 50


def _stock(name):
    api_key = os.getenv("ALPHA_VANTAGE_API_KEY")
    if not api_key:
        return "Set ALPHA_VANTAGE_API_KEY in your local .env to check stocks, senpai."
    symbol = _STOCKS.get(name.casefold(), name.upper())
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.:-]{0,17}", symbol):
        return "Say the stock's ticker symbol, senpai."
    data = _json("https://www.alphavantage.co/query", function="TIME_SERIES_DAILY", symbol=symbol, apikey=api_key)
    rows = sorted(data.get("Time Series (Daily)", {}).items())
    if not rows:
        return "Alpha Vantage didn't return daily prices. Check the ticker or your API quota, senpai."
    prices = [float(row["4. close"]) for _, row in rows]
    date, close = rows[-1][0], prices[-1]
    result = f"{symbol} last closed at {close:,.2f} on {date}."
    if len(prices) >= 15:
        trend = "above" if close >= sum(prices[-15:]) / 15 else "below"
        result += f" The 14-period RSI is {_rsi(prices):.1f}, and the close is {trend} its 15-day average."
    print(f"Alpha Vantage daily series: {symbol}. Latest reported close, market currency.")
    return result


def _crypto_market():
    data = _json("https://api.coingecko.com/api/v3/global")["data"]
    return (f"CoinGecko reports total crypto market value of {data['total_market_cap']['usd']/1e9:,.1f} "
            f"billion US dollars. Bitcoin dominance is {data['market_cap_percentage']['btc']:.1f} percent.")


def _headlines(topic=None, count=1):
    response = requests.get("https://news.google.com/rss" + ("/search" if topic else ""),
                            params={"q": topic} if topic else {}, timeout=7)
    response.raise_for_status()
    items = ElementTree.fromstring(response.content).findall("./channel/item")[:count]
    headlines = [item.findtext("title") for item in items if item.findtext("title")]
    for item in items:
        print(f'{item.findtext("title")}\n{item.findtext("link")}')
    if not headlines:
        return "I couldn't find any headlines, senpai."
    if count == 1:
        return headlines[0]
    return "Here are the top headlines: " + "; ".join(f"{index}. {title}" for index, title in enumerate(headlines, 1))


def reply(text, cfg):
    command = re.sub(r"^(?:please |(?:can|could|would) you )", "", text.strip(), flags=re.I).rstrip("?! .")
    lower = command.casefold()
    weather = re.fullmatch(r"(?:(?:what|how)(?:['’]s| is) (?:the )?|tell me (?:the )?)?"
                           r"(?:weather|temperature)(?: (?:in|for) (.+))?", command, re.I)
    stock = re.fullmatch(r"(?:stock (?:price )?(?:for )?(.+)|(.+) stock(?: price)?)", command, re.I)
    coin = re.fullmatch(r"(?:price of )?([a-z]+)(?: price)?", lower)
    try:
        news_top = re.fullmatch(
            r"(?:check (?:for )?)?(?:the )?latest (.+?) news(?: and)?(?: tell me)?(?: the)? top ([1-5]) (?:ones|stories|headlines)",
            command, re.I)
        if news_top:
            return _headlines(news_top[1], int(news_top[2]))
        if re.fullmatch(r"(?:check (?:the )?|how (?:is|are) (?:the )?)?"
                        r"crypto(?:currenc(?:y|ies))?(?: market)?(?: value| prices?)?"
                        r"(?:,? how (?:is|it's) going)?", lower):
            return _crypto_market()
        if re.fullmatch(r"(?:towards|what(?:['’]s| is)|tell me)(?: the)? temperature", command, re.I):
            city = cfg.get("home_city") or _city_from_connection()
            return _weather(city) if city else "Tell me a city, like temperature in Mumbai, senpai."
        if weather:
            city = weather[1] or cfg.get("home_city") or _city_from_connection()
            return _weather(city) if city else "Tell me a city, like weather in Mumbai, senpai."
        if stock:
            return _stock(stock[1] or stock[2])
        if coin and coin[1] in _COINS and ("price" in lower or lower in {"bitcoin", "ethereum"}):
            name = _COINS[coin[1]]
            data = _json("https://api.coingecko.com/api/v3/simple/price", ids=name, vs_currencies="usd",
                         include_24hr_change="true")[name]
            return f"{name.title()} is {data['usd']:,.2f} US dollars, with a 24-hour change of {data['usd_24h_change']:+.2f} percent."
        if lower in {"crypto market", "crypto market overview"}:
            return _crypto_market()
        if lower in {"where am i", "my location"}:
            city = _city_from_connection()
            return f"Your connection appears to be near {city}, senpai." if city else "I couldn't estimate your city, senpai."
        match = re.fullmatch(r"(?:distance|travel time|driving time) from (.+?) to (.+)", command, re.I)
        if match:
            return _travel(match[1], match[2])
        match = re.fullmatch(r"(?:directions to|navigate to|how far is) (.+)", command, re.I)
        if match:
            params = {"api": 1, "destination": match[1]}
            return web._open_in("default", "https://www.google.com/maps/dir/?" + urlencode(params))
        match = re.fullmatch(r"find (.+) near me", command, re.I)
        if match:
            params = {"api": 1, "query": match[1] + " near me"}
            return web._open_in("default", "https://www.google.com/maps/search/?" + urlencode(params))
        match = re.fullmatch(r"(?:wikipedia|search wikipedia for) (.+)", command, re.I)
        if match:
            return web._open_in("default", "https://en.wikipedia.org/w/index.php?" + urlencode({"search": match[1]}))
        match = re.fullmatch(
            r"(?:(?:show|read)(?: me)? |what(?:['’]s| is) )?(?:the )?(?:latest )?"
            r"(?:headlines|(?:google )?news)(?: (?:about|on) (.+)| today)?", command, re.I
        )
        if match:
            return _headlines(match[1])
        match = re.fullmatch(r"(?:play|search for) (.+) (?:on|from) spotify", command, re.I)
        if match:
            return web._open_in("default", "https://open.spotify.com/search/" + requests.utils.quote(match[1], safe=""))
        match = re.fullmatch(r"(?:draft|send) (?:a )?whatsapp message to (.+?)(?:[:,]\s*| saying )(.+)", command, re.I)
        if match:
            contacts = json.loads(os.getenv("RIRURU_WHATSAPP_CONTACTS") or "{}")
            if not isinstance(contacts, dict):
                return "The local WhatsApp contact list must be a JSON object, senpai."
            matched = next((phone for name, phone in contacts.items()
                            if name.casefold() == match[1].strip().casefold()), "")
            number = str(matched).removeprefix("+")
            if not re.fullmatch(r"[1-9]\d{6,14}", number):
                return "Add that contact with an international number in your local WhatsApp contact list, senpai."
            opened = web._open_in("default", f"https://wa.me/{number}?" + urlencode({"text": match[2]}))
            return "Your WhatsApp draft is ready. Review it and press Send." if opened.startswith("Opened") else opened
        if lower in {"tell me a joke", "belly me a joke", "make me laugh"}:
            return "Why did the programmer quit their job? They didn't get arrays."
    except (requests.RequestException, ValueError, KeyError, TypeError, ElementTree.ParseError) as exc:
        print(f"[info] {type(exc).__name__}")
        return "I couldn't get verified data from that service right now, senpai."
    return None
