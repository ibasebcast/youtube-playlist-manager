"""Google OAuth endpoints."""
from homeassistant.components.application_credentials import AuthorizationServer

async def async_get_authorization_server(hass):
    return AuthorizationServer("https://accounts.google.com/o/oauth2/v2/auth", "https://oauth2.googleapis.com/token")
