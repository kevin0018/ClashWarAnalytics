import requests
from src.config import Config
from src.redaction import http_diagnostic

class CoCClient:
    """Wrapper client to interact with Clash of Clans API."""

    def __init__(self):
        self.base_url = Config.BASE_URL
        self.headers = Config.HEADERS

    def _get(self, endpoint: str):
        """Internal helper method to handle GET requests and errors."""
        url = f"{self.base_url}{endpoint}"

        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.raise_for_status()
            return response.json()

        except requests.exceptions.HTTPError as err:
            status = getattr(err.response, "status_code", None)
            if status == 403:
                print(f"[ERROR 403] Access denied. Your IP might have changed.")
            elif status == 404:
                print(f"[ERROR 404] Resource not found. Check if the Tag is correct.")
            else:
                print(f"[ERROR] HTTP Error: {http_diagnostic(err)}")
            return None
        except Exception as e:
            print(f"[ERROR] Connection failed: {http_diagnostic(e)}")
            return None

    def get_clan_info(self, clan_tag: str):
        """Fetches basic clan information."""
        encoded_tag = clan_tag.replace("#", "%23")
        return self._get(f"/clans/{encoded_tag}")

    def get_league_group(self, clan_tag: str):
        """Fetches the current war league group (needed to access rounds)."""
        encoded_tag = clan_tag.replace("#", "%23")
        return self._get(f"/clans/{encoded_tag}/currentwar/leaguegroup")

    def get_league_war(self, war_tag: str):
        """Fetches the details for a Clan War League war."""
        encoded_tag = war_tag.replace("#", "%23")
        return self._get(f"/clanwarleagues/wars/{encoded_tag}")
