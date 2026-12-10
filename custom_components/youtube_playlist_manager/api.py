"""Async YouTube Data API client."""
import asyncio
import re
import time
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

class YouTube:
    def __init__(self, hass, oauth):
        self.http = async_get_clientsession(hass)
        self.oauth = oauth
        self.lock = asyncio.Lock()
        self.search_cache = {}

    async def request(self, method, resource, params=None, body=None):
        await self.oauth.async_ensure_token_valid()
        headers = {"Authorization": "Bearer " + self.oauth.token["access_token"]}
        async with self.http.request(method, "https://www.googleapis.com/youtube/v3/" + resource, params=params, json=body, headers=headers, timeout=30) as response:
            if response.status >= 400:
                try:
                    error = (await response.json()).get("error", {})
                    reason = (error.get("errors") or [{}])[0].get("reason", "")
                except (ValueError, TypeError):
                    reason = ""
                raise HomeAssistantError(f"YouTube API HTTP {response.status}: {reason or 'Request failed'}")
            return await response.json() if response.status != 204 else {}

    async def pages(self, resource, params):
        items = []
        params = dict(params, maxResults=50)
        while True:
            result = await self.request("GET", resource, params)
            items.extend(result.get("items", []))
            if not result.get("nextPageToken"):
                return items
            params["pageToken"] = result["nextPageToken"]

    async def search(self, query):
        key = query.strip().casefold()
        cached = self.search_cache.get(key)
        if cached and time.monotonic() - cached[0] < 900:
            return cached[1]
        result = await self.request("GET", "search", {"part":"snippet","type":"video","q":query,"maxResults":5,"videoEmbeddable":"true"})
        items = result.get("items", [])
        if len(self.search_cache) >= 200:
            self.search_cache.pop(next(iter(self.search_cache)))
        self.search_cache[key] = (time.monotonic(), items)
        return items

    async def durations(self, ids):
        """Fetch durations in batches of 50; unavailable videos remain unknown."""
        durations = {}
        ids = list(dict.fromkeys(ids))
        for offset in range(0, len(ids), 50):
            result = await self.request("GET", "videos", {"part":"contentDetails","id":",".join(ids[offset:offset+50])})
            for item in result.get("items", []):
                value = item.get("contentDetails", {}).get("duration", "")
                match = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", value)
                if match:
                    days, hours, minutes, seconds = (int(x or 0) for x in match.groups())
                    durations[item["id"]] = days*86400 + hours*3600 + minutes*60 + seconds
        return durations

    async def add(self, playlist, ids):
        async with self.lock:
            items = await self.pages("playlistItems", {"part":"snippet","playlistId":playlist})
            existing = {item["snippet"]["resourceId"].get("videoId") for item in items}
            added = []
            for video in ids:
                if video not in existing:
                    await self.request("POST","playlistItems",{"part":"snippet"},{"snippet":{"playlistId":playlist,"resourceId":{"kind":"youtube#video","videoId":video}}})
                    existing.add(video)
                    added.append(video)
            return {"added":added}
