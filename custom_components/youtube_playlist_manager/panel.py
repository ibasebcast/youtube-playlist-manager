"""Register a native Home Assistant sidebar panel."""
from pathlib import Path
from homeassistant.components import frontend, panel_custom
from homeassistant.components.http import StaticPathConfig

URL = "/youtube_playlist_manager_static"

async def async_register_panel(hass):
    if not hass.data.get("youtube_playlist_manager_static"):
        await hass.http.async_register_static_paths([StaticPathConfig(URL, str(Path(__file__).parent / "www"), False)])
        hass.data["youtube_playlist_manager_static"] = True
    await panel_custom.async_register_panel(
        hass, frontend_url_path="youtube-playlists",
        webcomponent_name="youtube-playlist-panel",
        sidebar_title="YouTube Playlists", sidebar_icon="mdi:youtube",
        module_url=URL + "/panel.js?v=2026.12.5", require_admin=True,
    )

def async_remove_panel(hass):
    frontend.async_remove_panel(hass, "youtube-playlists")
