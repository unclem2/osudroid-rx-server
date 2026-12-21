from fastapi import APIRouter, Depends
from pydantic import BaseModel

from config import Config
from objects.dependencies.config import get_config
import json

router = APIRouter()

php_file = True


class UpdateInfo(BaseModel):
    version_code: int
    link: str
    changelog: str


class UpdateResponse(BaseModel):
    status: str = "success"
    data: UpdateInfo


@router.get("")
async def send_update(config: Config = Depends(get_config)):
    metadata = json.load(open("static/output-metadata.json"))

    version_code = metadata.get("elements", {})[0].get("versionCode", 0)
    version_name = metadata.get("elements", {})[0].get("versionName", "")
    link = config.host + "/static/" + metadata.get("elements", {})[0].get("link", "")

    data = {
        "version_code": version_code,
        "link": link,
        "changelog": config.client_changelog,
    }
    return data
