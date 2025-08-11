import json
import logging
from typing import Any

import httpx

from .constants import DEFAULT_USER_AGENT
from .exceptions import CloudflareCookieExpiredException
from .logger import logger as package_logger


class ManagmentClient:
    def __init__(
        self,
        logger: logging.Logger | None = None,
        user_agent: str | None = None,
    ):
        self.logger = logger or package_logger
        self.user_agent = user_agent or DEFAULT_USER_AGENT
        self.url = "https://managment.io/signin/"
        self._session = httpx.AsyncClient()
        self._phpsessid: str | None = None
        self._auid: str | None = None
        self._lng: str = "en"

    async def _request(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        data: dict[str, Any] | str | None = None,
    ) -> httpx.Response:
        response = await self._session.request(method, url, headers=headers, data=data)  # type: ignore
        if response.status_code == 403:
            raise CloudflareCookieExpiredException(
                "Cloudflare cookie expired. Please update the cookie."
            )

        return response

    def _headers(self, cf_clearance: str) -> dict[str, str]:
        headers = {
            "accept": "application/json, text/plain, */*",
            "accept-language": "en-US,en;q=0.5",
            "content-type": "application/json",
            "origin": "https://managment.io",
            "priority": "u=1, i",
            "referer": "https://managment.io/signin/",
            "sec-ch-ua": '"Not)A;Brand";v="8", "Chromium";v="138", "Brave";v="138"',
            "sec-ch-ua-arch": '"x86"',
            "sec-ch-ua-bitness": '"64"',
            "sec-ch-ua-full-version-list": '"Not)A;Brand";v="8.0.0.0", "Chromium";v="138.0.0.0", "Brave";v="138.0.0.0"',
            "sec-ch-ua-mobile": "?0",
            "sec-ch-ua-model": '""',
            "sec-ch-ua-platform": '"Linux"',
            "sec-ch-ua-platform-version": '"6.14.2"',
            "sec-fetch-dest": "empty",
            "sec-fetch-mode": "cors",
            "sec-fetch-site": "same-origin",
            "sec-gpc": "1",
            "user-agent": self.user_agent,
            "x-requested-with": "XMLHttpRequest",
            "x-time-zone": "GMT+05",
            "Cookie": f"cf_clearance={cf_clearance}; PHPSESSID={self._phpsessid}; auid={self._auid}; lng={self._lng}",
        }
        return headers

    async def login(
        self,
        login: str,
        password: str,
        cf_clearance: str,
        recaptcha_token: str,
    ) -> None:
        await self.get_initial_cookies(cf_clearance)
        payload = json.dumps(
            {
                "login": login,
                "password": password,
                "g-recaptcha-response": recaptcha_token,
            }
        )
        headers = self._headers(cf_clearance)
        response = await self._request("POST", self.url, headers, payload)
        print(response.text)

    async def get_initial_cookies(self, clearance_cookie: str) -> None:
        headers = headers = {
            "Cookie": f"cf_clearance={clearance_cookie}",
            "user-agent": self.user_agent,
        }
        response = await self._request("GET", self.url, headers)
        assert response.status_code == 200, (
            f"Response is not 200. {response.status_code}, reason: {response.reason_phrase}"
        )
        self._phpsessid = self._session.cookies.get("PHPSESSID")
        self._auid = self._session.cookies.get("auid")
        # self._lng = self._session.cookies.get("lng") or "en"
        assert self._phpsessid, "PHPSESSID cookie not found"
        assert self._auid, "auid cookie not found"
        print("Initial cookies loaded")
        print("\n\n")
