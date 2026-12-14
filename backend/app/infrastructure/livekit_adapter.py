from livekit import api
from app.domain.interfaces import IMediaProvider


class LiveKitMediaAdapter(IMediaProvider):
    def __init__(self, url: str, api_key: str, api_secret: str) -> None:
        self._url = url
        self._api_key = api_key
        self._api_secret = api_secret

    async def create_room(self, room_name: str) -> None:
        lk_api = api.LiveKitAPI(
            url=self._url,
            api_key=self._api_key,
            api_secret=self._api_secret,
        )
        try:
            await lk_api.room.create_room(api.CreateRoomRequest(name=room_name))
        finally:
            await lk_api.aclose()

    def generate_participant_token(
        self, room_name: str, participant_id: str, participant_name: str, can_publish: bool = True
    ) -> str:
        token = (
            api.AccessToken(self._api_key, self._api_secret)
            .with_identity(participant_id)
            .with_name(participant_name)
            .with_grants(
                api.VideoGrants(
                    room_join=True,
                    room=room_name,
                    can_publish=can_publish,
                    can_subscribe=True,
                )
            )
        )
        return token.to_jwt()