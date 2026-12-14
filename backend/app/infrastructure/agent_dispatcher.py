import json
from livekit import api
from app.domain.entities import DomainCategory
from app.domain.interfaces import IAgentDispatcher


class LiveKitAgentDispatcher(IAgentDispatcher):
    def __init__(self, url: str, api_key: str, api_secret: str) -> None:
        self._url = url
        self._api_key = api_key
        self._api_secret = api_secret

    async def dispatch_triage_agent(
        self, room_name: str, ticket_id: str, category: DomainCategory, initial_issue: str
    ) -> None:
        lk_api = api.LiveKitAPI(
            url=self._url,
            api_key=self._api_key,
            api_secret=self._api_secret,
        )
        try:
            metadata = json.dumps({
                "ticket_id": ticket_id,
                "category": category.value,
                "initial_issue": initial_issue,
            })
            await lk_api.agent_dispatch.create_dispatch(
                api.CreateAgentDispatchRequest(
                    agent_name="consult-triage-agent",
                    room=room_name,
                    metadata=metadata,
                )
            )
        finally:
            await lk_api.aclose()