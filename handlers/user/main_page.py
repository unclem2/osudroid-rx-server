import json
import pathlib

from fastapi import APIRouter, Depends, Request
from fastapi.templating import Jinja2Templates

from config import Config
from objects.dependencies.config import get_config
from objects.dependencies.services import get_player_service
from objects.services.player import PlayerService

templates = Jinja2Templates(directory="templates")


forced_route = ""

router = APIRouter()


@router.get("/", include_in_schema=False)
async def index(
    request: Request,
    config: Config = Depends(get_config),
    player_service: PlayerService = Depends(get_player_service),
):
    title = config.server_name
    changelog = config.client_changelog

    metadata = json.load(pathlib.Path("static/output-metadata.json").open())

    version = metadata.get("elements", {})[0].get("versionName", "")
    download_link = (
        config.host + "/static/" + metadata.get("elements", {})[0].get("link", "")
    )

    return templates.TemplateResponse(
        request,
        "main_page.html",
        {
            "players": await player_service.get_player_count(),
            "online": await player_service.get_online_players_count(),
            "title": title,
            "changelog": changelog,
            "download_link": download_link,
            "version": version,
        },
    )
