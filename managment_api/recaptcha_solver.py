import asyncio
import logging

from twocaptcha import TwoCaptcha  # type: ignore

from .exceptions import ReCaptchaSolverException
from .logger import logger as package_logger


class ReCaptchaSolver:
    def __init__(
        self,
        api_key: str,
        user_agent: str | None = None,
        logger: logging.Logger | None = None,
        min_score: float = 0.9,
    ):
        self.api_key = api_key
        self.user_agent = user_agent
        self.logger = logger or package_logger
        self.solver = TwoCaptcha(self.api_key)
        self.site_key = "6LfwSLcqAAAAAPapFuBQuC6mlpfZX9Zw16hscdxx"
        self.url = "https://managment.io/signin"
        self.recaptcha_version = "v3"
        self.recaptcha_score = min_score

    def solve(self) -> str:
        try:
            self.logger.debug("Solving recaptcha ...")
            result = self.solver.recaptcha(  # type: ignore
                sitekey=self.site_key,
                url=self.url,
                version=self.recaptcha_version,
                score=self.recaptcha_score,
            )
            if not result:
                raise ReCaptchaSolverException("No result from recaptcha solver")
            return str(result["code"])  # type: ignore

        except Exception as e:
            raise ReCaptchaSolverException(f"An error occurred: {e}")

    async def async_solve(self) -> str:
        return await asyncio.to_thread(lambda: self.solve())
