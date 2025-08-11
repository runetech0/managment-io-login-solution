import asyncio
import json
import logging
import re
import time
from typing import Any

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from twocaptcha import TwoCaptcha  # type: ignore

from .constants import DEFAULT_USER_AGENT
from .exceptions import (
    CloudflareParamsNotFound,
    CloudflareSolverException,
    CloudflareSolverTimeoutException,
)
from .logger import logger as package_logger

"""
When a web page first loads, some JavaScript functions and objects (such as window.turnstile) may already be initialized
and executed. If the interception script is launched too late, this may lead to the fact that the necessary parameters 
will already be lost, or the script simply will not have time to intercept the right moment. Refreshing the page ensures
that everything starts from scratch and you trigger the interception at the right time.
"""
intercept_script = """ 
    console.clear = () => console.log('Console was cleared')
    const i = setInterval(()=>{
    if (window.turnstile)
     console.log('success!!')
     {clearInterval(i)
         window.turnstile.render = (a,b) => {
          let params = {
                sitekey: b.sitekey,
                pageurl: window.location.href,
                data: b.cData,
                pagedata: b.chlPageData,
                action: b.action,
                userAgent: navigator.userAgent,
            }
            console.log('intercepted-params:' + JSON.stringify(params))
            window.cfCallback = b.callback
            return        } 
    }
},50)    
"""


class CloudflareSolver:
    def __init__(
        self,
        two_captcha_api_key: str,
        user_agent: str | None = None,
        logger: logging.Logger | None = None,
        headless: bool = True,
    ) -> None:
        self.two_captcha_api_key = two_captcha_api_key
        self.user_agent = user_agent or DEFAULT_USER_AGENT
        self.url = "https://managment.io/signin/"
        self.cookie: dict[str, Any] = {}
        self.logger = logger or package_logger
        self.headless = headless

    async def async_solve(self) -> tuple[dict[str, Any], str]:
        return await asyncio.to_thread(lambda: self.solve())

    def solve(self) -> tuple[dict[str, Any], str]:
        chrome_options = Options()
        # chrome_options.add_argument(
        #     "user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) "
        #     "Chrome/126.0.0.0 Safari/537.36",
        # )
        chrome_options.add_argument(f"user-agent={self.user_agent}")
        if self.headless:
            chrome_options.add_argument("--headless")
        # Set logging preferences to capture only console logs
        chrome_options.set_capability("goog:loggingPrefs", {"browser": "INFO"})  # type: ignore
        with webdriver.Chrome(
            service=Service(), options=chrome_options
        ) as self.browser:
            self.browser.get(self.url)
            self.logger.info("Browser started")

            params = self._get_captcha_params(self.browser, intercept_script)
            if not params:
                raise CloudflareParamsNotFound(
                    "Cloudflare parameters were not extracted from the browser. "
                )

            try:
                token = self._solver_captcha(params)
                self.logger.info(f"Solved cloud token: {token}")

            except Exception as e:
                raise CloudflareSolverException(f"An error occurred: {e}")

            self.send_token_callback(token)
            for _ in range(10):
                self.cookie = self.browser.get_cookie("cf_clearance")  # type: ignore
                time.sleep(1)
                if self.cookie:
                    return self.cookie, self.user_agent

            raise CloudflareSolverTimeoutException("Cloudflare cookie was timeout")

    def _get_captcha_params(
        self, browser: webdriver.Chrome, script: str
    ) -> dict[str, Any]:
        """
        Refreshes the page, injects a JavaScript script to intercept Turnstile parameters, and retrieves them.

        Args:
            script (str): The JavaScript code to be injected.

        Returns:
            dict: The intercepted Turnstile parameters as a dictionary.
        """
        browser.refresh()  # Refresh the page to ensure the script is applied correctly

        browser.execute_script(script)  # type: ignore

        time.sleep(5)  # Allow some time for the script to execute

        logs = browser.get_log("browser")  # type: ignore
        params = None
        for log in logs:
            if "intercepted-params:" in log["message"]:
                log_entry = log["message"].encode("utf-8").decode("unicode_escape")
                match = re.search(r"intercepted-params:({.*?})", log_entry)
                if match:
                    json_string = match.group(1)
                    params = json.loads(json_string)
                    break
        self.logger.info("Parameters received")
        return params  # type: ignore

    def _solver_captcha(self, params: dict[str, Any]) -> str:
        """
        Solves the Turnstile captcha using the 2Captcha service.

        Args:
            apikey (str): The 2Captcha API key.
            params (dict): The intercepted Turnstile parameters.

        Returns:
            str: The solved captcha token.
        """
        self.user_agent = params["userAgent"]
        solver = TwoCaptcha(self.two_captcha_api_key)
        result = solver.turnstile(  # type: ignore
            sitekey=params["sitekey"],
            url=params["pageurl"],
            action=params["action"],
            data=params["data"],
            pagedata=params["pagedata"],
            useragent=params["userAgent"],
        )
        self.logger.info("Captcha solved")
        return result["code"]  # type: ignore

    def send_token_callback(self, token: str) -> None:
        """
        Executes the callback function with the given token.

        Args:
            token (str): The solved captcha token.
        """
        script = f"cfCallback('{token}')"
        self.browser.execute_script(script)  # type: ignore
        self.logger.info("The token is sent to the callback function")
