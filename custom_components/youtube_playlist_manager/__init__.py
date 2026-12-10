"""Register playlist actions."""
import voluptuous as vol
from homeassistant.core import SupportsResponse
from homeassistant.helpers import config_entry_oauth2_flow as oauth
from homeassistant.helpers import config_validation as cv
from .api import YouTube
from .panel import async_register_panel, async_remove_panel

DOMAIN = "youtube_playlist_manager"

async def async_setup_entry(hass, entry):
    implementation = await oauth.async_get_config_entry_implementation(hass, entry)
    session = oauth.OAuth2Session(hass, entry, implementation)
    await session.async_ensure_token_valid()
    api = YouTube(hass, session)
    entry.runtime_data = api

    async def handle(call):
        d = dict(call.data)
        action = call.service
        if action == "list_playlists":
            return {"items":await api.pages("playlists",{"part":"snippet,status","mine":"true"})}
        if action == "list_videos":
            items = await api.pages("playlistItems",{"part":"snippet","playlistId":d["playlist_id"]})
            durations = await api.durations([v["snippet"]["resourceId"]["videoId"] for v in items])
            return {"items":items,"durations":durations}
        if action == "search":
            return {"items":await api.search(d["query"])}
        if action == "create_playlist":
            result = await api.request("POST","playlists",{"part":"snippet,status"},{"snippet":{"title":d["title"],"description":d["description"]},"status":{"privacyStatus":d["privacy"]}})
            return {"id":result["id"],"url":"https://www.youtube.com/playlist?list="+result["id"]}
        if action == "update_playlist":
            await api.request("PUT","playlists",{"part":"snippet,status"},{"id":d["playlist_id"],"snippet":{"title":d["title"],"description":d["description"]},"status":{"privacyStatus":d["privacy"]}})
        if action == "add_videos":
            return await api.add(d["playlist_id"],d["video_ids"])
        if action == "move_video":
            await api.request("PUT","playlistItems",{"part":"snippet"},{"id":d["item_id"],"snippet":{"playlistId":d["playlist_id"],"resourceId":{"kind":"youtube#video","videoId":d["video_id"]},"position":d["position"]}})
        if action == "remove_video":
            await api.request("DELETE","playlistItems",{"id":d["item_id"]})
        if action == "delete_playlist":
            await api.request("DELETE","playlists",{"id":d["playlist_id"]})
        return {"success":True}

    schemas = {
        "list_playlists": {},
        "list_videos": {vol.Required("playlist_id"):cv.string},
        "search": {vol.Required("query"):cv.string},
        "create_playlist": {vol.Required("title"):cv.string,vol.Optional("description",default=""):cv.string,vol.Optional("privacy",default="unlisted"):vol.In(["private","public","unlisted"])},
        "update_playlist": {vol.Required("playlist_id"):cv.string,vol.Required("title"):cv.string,vol.Required("description"):cv.string,vol.Required("privacy"):vol.In(["private","public","unlisted"])},
        "add_videos": {vol.Required("playlist_id"):cv.string,vol.Required("video_ids"):vol.All(cv.ensure_list,[vol.Match(r"^[A-Za-z0-9_-]{11}$")])},
        "move_video": {vol.Required("item_id"):cv.string,vol.Required("playlist_id"):cv.string,vol.Required("video_id"):cv.string,vol.Required("position"):vol.All(vol.Coerce(int), vol.Range(min=0))},
        "remove_video": {vol.Required("item_id"):cv.string},
        "delete_playlist": {vol.Required("playlist_id"):cv.string},
    }
    for name, schema in schemas.items():
        hass.services.async_register(DOMAIN,name,handle,schema=vol.Schema(schema),supports_response=SupportsResponse.OPTIONAL)
    await async_register_panel(hass)
    return True

async def async_unload_entry(hass, entry):
    async_remove_panel(hass)
    for name in ("list_playlists","list_videos","search","create_playlist","update_playlist","add_videos","move_video","remove_video","delete_playlist"):
        hass.services.async_remove(DOMAIN,name)
    return True
