import json
from datetime import datetime

from osudroid_api_wrapper import ModList

from objects.clients.processor import ProcessorClient
from objects.models.beatmap import BeatmapModel
from objects.models.processor.output.performance_attrs import (
    ProcessorPerformanceAttributesModel,
)
from objects.models.processor.output.score import ProcessorScoreModel
from objects.models.score import ScoreModel
from objects.repositories.score import ScoreRepository
from objects.schemas.score import ScoreStatus
from objects.services.beatmap import BeatmapService
from objects.services.player import PlayerService


class ScoreService:
    def __init__(
        self,
        score_repository: ScoreRepository,
        player_service: PlayerService,
        beatmap_service: BeatmapService,
        processor_client: ProcessorClient,
    ):
        self.score_repository = score_repository
        self.player_service = player_service
        self.beatmap_service = beatmap_service
        self.processor_client = processor_client

    async def from_id(self, score_id: int) -> ScoreModel | None:
        return await self.score_repository.from_id(score_id)

    async def beatmap_scores(
        self,
        beatmap_md5: str,
        order_by: str = "score",
        mods: ModList | None = None,
    ) -> list[ScoreModel]:
        return await self.score_repository.beatmap_scores(
            beatmap_md5, order_by, mods=mods
        )

    async def player_scores(
        self, player_id: int, status: str, order_by: str = "date", limit: int = 100
    ) -> list[ScoreModel]:
        return await self.score_repository.player_scores(
            player_id, status, order_by, limit
        )

    async def player_top_scores(
        self, player_id: int, limit: int = 100
    ) -> list[ScoreModel]:
        return await self.score_repository.player_top_scores(player_id, limit)

    async def global_top_scores(
        self, limit: int = 10, mods: ModList | None = None
    ) -> list[ScoreModel]:
        return await self.score_repository.global_top_scores(limit, mods)

    async def player_first_places(
        self, player_id: int, order_by: str = "score", limit: int = 100
    ) -> list[ScoreModel]:
        return await self.score_repository.player_first_places(
            player_id, order_by, limit
        )

    async def player_beatmap_scores(
        self, player_id: int, beatmap_md5: str
    ) -> list[ScoreModel]:
        return await self.score_repository.player_beatmap_scores(player_id, beatmap_md5)

    async def recent_score(self, player_id: int, offset: int = 0) -> ScoreModel | None:
        return await self.score_repository.recent_score(player_id, offset)

    async def from_submit(
        self, submit_string: str, player_id: int
    ) -> ScoreModel | None:
        score_data = submit_string.split(" ")

        if len(score_data) < 18:
            return None

        score = ScoreModel()

        player = await self.player_service.from_uid(player_id)
        if not player:
            return None  # Player not found

        if score_data[17] != player.username:
            return None

        score.player_id = player.id
        score.player = player

        if player.online_state.playing:
            score.md5 = player.online_state.playing

        beatmap = await self.beatmap_service.from_md5(score.md5)
        if not beatmap:
            return None  # Beatmap not found

        score.beatmap_id = beatmap.id
        score.beatmap = beatmap

        score.mods = ModList.from_dict(json.loads(score_data[0]))
        score.score, score.max_combo = map(int, score_data[1:3])
        score.grade = score_data[3]
        score.hgeki, score.h300, score.hkatsu, score.h100, score.h50, score.hmiss = map(
            int, score_data[4:10]
        )
        (
            score.sliderheadhits,
            score.slidertickhits,
            score.sliderrepeathits,
            score.sliderendhits,
        ) = map(int, score_data[10:14])
        score.accuracy = float(score_data[14]) * 100
        score.date = datetime.fromtimestamp(int(score_data[15]) / 1000)
        score.fc = score_data[16] == "true" or score_data[16] == "1"

        pp_attrs = await self.processor_client.calculate_score(score)
        if pp_attrs:
            score.pp = pp_attrs.total
            score.pp_version = pp_attrs.pp_version
            score.status = await self.calc_status(score)
            if score.status == ScoreStatus.UNRANKED:
                score.pp = 0.0
        else:
            score.pp = 0.0
            score.status = ScoreStatus.SUBMITTED

        return score

    async def save(self, score: ScoreModel) -> ScoreModel:
        return await self.score_repository.save(score)

    async def update(self, score: ScoreModel) -> ScoreModel:
        return await self.score_repository.update(score)

    async def score_global_placement(self, score: ScoreModel) -> int:
        return await self.score_repository.score_global_placement(score)

    async def calculate(
        self,
        beatmap: BeatmapModel,
        mods: list,
        acc: float | None,
        miss: int | None,
        combo: int | None,
        h300: int | None,
        h100: int | None,
        h50: int | None,
        hgeki: int | None,
        hkatsu: int | None,
        slidertickhits: int | None,
        sliderendhits: int | None,
        sliderheadhits: int | None,
        sliderrepeathits: int | None,
    ) -> ProcessorPerformanceAttributesModel | None:
        model = ScoreModel()
        model.beatmap = beatmap
        model.md5 = beatmap.md5
        model.mods = ModList.from_dict(mods) if isinstance(mods, list) else mods
        if acc is not None:
            model.accuracy = acc
        if miss is not None:
            model.hmiss = miss
        if combo is not None:
            model.max_combo = combo
        if h300 is not None:
            model.h300 = h300
        if h100 is not None:
            model.h100 = h100
        if h50 is not None:
            model.h50 = h50
        if hgeki is not None:
            model.hgeki = hgeki
        if hkatsu is not None:
            model.hkatsu = hkatsu
        if slidertickhits is not None:
            model.slidertickhits = slidertickhits
        if sliderendhits is not None:
            model.sliderendhits = sliderendhits
        if sliderheadhits is not None:
            model.sliderheadhits = sliderheadhits
        if sliderrepeathits is not None:
            model.sliderrepeathits = sliderrepeathits

        response: ProcessorPerformanceAttributesModel | None = (
            await self.processor_client.calculate_score(model)
        )
        return response

    async def calculate_full(
        self,
        beatmap: BeatmapModel,
        mods: list,
        acc: float | None,
        miss: int | None,
        combo: int | None,
        h300: int | None,
        h100: int | None,
        h50: int | None,
        hgeki: int | None,
        hkatsu: int | None,
        slidertickhits: int | None,
        sliderendhits: int | None,
        sliderheadhits: int | None,
        sliderrepeathits: int | None,
    ) -> ProcessorScoreModel | None:
        model = ScoreModel()
        model.beatmap = beatmap
        model.md5 = beatmap.md5
        model.mods = ModList.from_dict(mods) if isinstance(mods, list) else mods
        if acc is not None:
            model.accuracy = acc
        if miss is not None:
            model.hmiss = miss
        if combo is not None:
            model.max_combo = combo
        if h300 is not None:
            model.h300 = h300
        if h100 is not None:
            model.h100 = h100
        if h50 is not None:
            model.h50 = h50
        if hgeki is not None:
            model.hgeki = hgeki
        if hkatsu is not None:
            model.hkatsu = hkatsu
        if slidertickhits is not None:
            model.slidertickhits = slidertickhits
        if sliderendhits is not None:
            model.sliderendhits = sliderendhits
        if sliderheadhits is not None:
            model.sliderheadhits = sliderheadhits
        if sliderrepeathits is not None:
            model.sliderrepeathits = sliderrepeathits

        return await self.processor_client.calculate_score_full(model)

    def is_ranked(self, score: ScoreModel) -> bool:
        if score.mods.get_mod("RX") is None:
            return False

        if (
            score.mods.get_mod("WU")
            or score.mods.get_mod("WD")
            or score.mods.get_mod("AP")
        ):
            return False

        if (
            (da := score.mods.get_mod("DA"))
            and (
                setting := da.settings.get_setting("cs")
                or da.settings.get_setting("od")
            )
            and setting.value is not None
        ):
            return False

        return True

    async def calc_status(self, score: ScoreModel) -> ScoreStatus:
        if not self.is_ranked(score):
            return ScoreStatus.UNRANKED
        return await self.score_repository.calc_status(score)

    async def get_outdated(self, current_version: str) -> dict[str, list[ScoreModel]]:
        scores = await self.score_repository.get_outdated(current_version)
        grouped_by_md5 = {}
        for score in scores:
            if score.md5 not in grouped_by_md5:
                grouped_by_md5[score.md5] = []
            grouped_by_md5[score.md5].append(score)
        sorted_by_size = dict(
            sorted(grouped_by_md5.items(), key=lambda x: len(x[1]), reverse=True)
        )
        return sorted_by_size

    async def batch_update(self, updates: dict[int, dict]) -> None:
        await self.score_repository.batch_update(updates)

    async def scores_by_md5(self, md5: str) -> list[ScoreModel]:
        return await self.score_repository.scores_by_md5(md5)
