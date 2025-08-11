import asyncio

from managment_api.cloud_solver import CloudflareSolver


async def main() -> None:
    api_key = ""
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36"
    solver = CloudflareSolver(two_captcha_api_key=api_key, user_agent=user_agent)
    clearance_cookie, user_agent = await solver.async_solve()
    # Make sure to use the newly returned user agent for the next requests like login etc
    print(clearance_cookie, user_agent)


if __name__ == "__main__":
    asyncio.run(main())
