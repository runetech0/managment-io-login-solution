import asyncio

from managment_api.client import ManagmentClient
from managment_api.cloud_solver import CloudflareSolver
from managment_api.recaptcha_solver import ReCaptchaSolver


async def main() -> None:
    two_captcha_api_key = "ea5774b4366564a76e12377b5f5edf31"
    user_agent = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko)"

    username = "uiahdfajik"
    password = "1234551oiadfoia"

    print("Solving cloudflare ...")
    cloudflare_solver = CloudflareSolver(
        two_captcha_api_key=two_captcha_api_key, user_agent=user_agent
    )
    clearance_cookie, user_agent = await cloudflare_solver.async_solve()
    cloudflare_cookie_value = clearance_cookie["value"]

    # Save the cloudflare_cookie_value to a file for future use.
    # The cloudfalre cookie can be re-used for may be 15-45 minutes depending on the settings of the website.
    # I haven't tested the what are the settings of https://managment.io/signin/
    # But I think it's a good idea to save the cloudflare_cookie_value to a file for future use.
    # And to use it for 15-45 minutes.
    # And to update the cloudflare_cookie_value when it's expired.
    # And to use the cloudflare_cookie_value for the next login.

    print(f"Cloudflare solved: {user_agent}, {cloudflare_cookie_value}")

    re_captcha_solver = ReCaptchaSolver(api_key=two_captcha_api_key)
    print("Solving recaptcha ...")
    recaptcha_token = await re_captcha_solver.async_solve()

    # The re-captcha token can't be re-used.
    # It's for one time use only. Always get a new recaptcha_token when making a login request.

    print(f"Recaptcha solved: {recaptcha_token}")

    client = ManagmentClient(user_agent=user_agent)

    await client.login(
        login=username,
        password=password,
        cf_clearance=cloudflare_cookie_value,
        recaptcha_token=recaptcha_token,
    )


if __name__ == "__main__":
    asyncio.run(main())
