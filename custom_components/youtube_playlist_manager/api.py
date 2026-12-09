"""Async YouTube Data API client."""
import asyncio
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession

class YouTube:
    def __init__(self, hass, oauth):
        self.http = async_get_clientsession(hass)
        self.oauth = oauth
        self.lock = asyncio.Lock()

    async def request(self, method, resource, params=None, body=None):
        await self.oauth.async_ensure_token_valid()
        headers = {"Authorization": "Bearer " + self.oauth.token["access_token"]}
        async with self.http.request(method, "https://www.googleapis.com/youtube/v3/" + resource, params=params, json=body, headers=headers, timeout=30) as response:
            if response.status >= 400:
                raise HomeAssistantError(f"YouTube API returned HTTP {response.status}")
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
        result = await self.request("GET", "search", {"part":"snippet","type":"video","q":query,"maxResults":5,"videoEmbeddable":"true"})
        return result.get("items", [])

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
