"""Authorize a YouTube account."""
import logging
from homeassistant.helpers import config_entry_oauth2_flow

class ConfigFlow(config_entry_oauth2_flow.AbstractOAuth2FlowHandler, domain="youtube_playlist_manager"):
    DOMAIN = "youtube_playlist_manager"
    VERSION = 1

    @property
    def logger(self):
        return logging.getLogger(__name__)

    @property
    def extra_authorize_data(self):
        return {"scope": "https://www.googleapis.com/auth/youtube", "access_type": "offline", "prompt": "consent"}

    async def async_oauth_create_entry(self, data):
        await self.async_set_unique_id("youtube_playlist_manager")
        self._abort_if_unique_id_configured()
        return self.async_create_entry(title="YouTube Playlist Manager", data=data)
