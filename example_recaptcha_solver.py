import asyncio

from managment_api.recaptcha_solver import ReCaptchaSolver


async def main() -> None:
    api_key = ""
    solver = ReCaptchaSolver(api_key=api_key)
    token = await solver.async_solve()
    print(token)


if __name__ == "__main__":
    asyncio.run(main())
