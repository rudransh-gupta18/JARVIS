"""
services/weather.py — Real-time Weather Service for Jarvis (Zero API Key required)
"""

import requests
import urllib.parse

def get_weather(city: str = "") -> str:
    """
    Fetches real-time weather report from wttr.in.
    If city is empty, wttr.in auto-detects current location via IP.
    """
    clean_city = city.strip()
    encoded = urllib.parse.quote_plus(clean_city) if clean_city else ""
    url = f"https://wttr.in/{encoded}?format=j1"

    try:
        res = requests.get(url, timeout=7, headers={"User-Agent": "Jarvis-AI"})
        if res.status_code == 200:
            data = res.json()
            current = data.get("current_condition", [{}])[0]
            temp_c = current.get("temp_C", "N/A")
            feels_c = current.get("FeelsLikeC", "N/A")
            desc = current.get("weatherDesc", [{}])[0].get("value", "Clear")
            humidity = current.get("humidity", "N/A")
            
            # Location
            nearest = data.get("nearest_area", [{}])[0]
            area_name = nearest.get("areaName", [{}])[0].get("value", clean_city or "your area")

            return f"Currently in {area_name}, it is {temp_c}°C ({desc}), feels like {feels_c}°C with {humidity}% humidity, Sir."
    except Exception as e:
        print(f"[Weather Error] {e}")

    # Fallback to plain text format
    try:
        plain_url = f"https://wttr.in/{encoded}?format=3"
        res = requests.get(plain_url, timeout=5)
        if res.status_code == 200:
            return f"The current weather is: {res.text.strip()}, Sir."
    except Exception:
        pass

    return "I am currently unable to retrieve weather data. Please check your internet connection, Sir."
