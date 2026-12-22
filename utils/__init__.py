import logging
import os
import hashlib
import discord_webhook
import uuid

logger = logging.getLogger(__name__)


def make_safe(n: str):
    return n.lower().replace(" ", "")


def make_md5(n: str):
    return hashlib.md5(n.encode()).hexdigest()


def make_uuid(username: str = ""):
    return username + str(uuid.uuid4()).replace("-", "")


def check_folder():
    required_folders = ["replays", "beatmaps", "avatars", "banners"]

    if not os.path.isdir("data"):
        os.mkdir("data")

    for folder in required_folders:
        if not os.path.isdir(f"/srv/odrx_storage/dev/{folder}"):
            os.mkdir(f"/srv/odrx_storage/dev/{folder}")


def check_md5(n: str, md5: str):
    return hashlib.md5(n.encode()).hexdigest() == md5


async def send_webhook(
    url, content, isEmbed=False, title=None, title_url=None, thumbnail=None, footer=None
):
    webhook = discord_webhook.AsyncDiscordWebhook(url=url)
    if isEmbed is not False:
        embed = discord_webhook.DiscordEmbed(title=title, description=content)
        embed.set_url(title_url) if title_url is not None else ""
        embed.set_thumbnail(thumbnail) if thumbnail is not None else ""
        embed.set_footer(footer) if footer is not None else ""
        webhook.add_embed(embed)
        try:
            await webhook.execute()
        except Exception:
            return logger.error("Error while sending webhook")
        return logger.info("Embed Webhook sent successfully")
    webhook.set_content(content)
    try:
        await webhook.execute()
        logger.info("Webhook sent successfully ")
    except Exception:
        return logger.error("Error while sending webhook")


# async def get_countries():
#     countries = await glob.db.fetchall(
#         "SELECT DISTINCT country FROM users WHERE country IS NOT NULL ORDER BY country"
#     )
#     return [row["country"] for row in countries] if countries else []


def is_convertable(value, type):
    try:
        type(value)
        return True
    except ValueError:
        return False


def timer(func):
    import time

    async def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = await func(*args, **kwargs)
        end = time.perf_counter()
        logging.debug(f"{func.__name__} took {end - start:.4f} seconds")
        return result

    return wrapper
