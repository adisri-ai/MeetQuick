import json
import os
import httpx
from dotenv import load_dotenv
from livekit.agents import (
    Agent,
    AgentSession,
    JobContext,
    RunContext,
    WorkerOptions,
    cli,
    function_tool,
)
from livekit.plugins import deepgram, openai, silero

load_dotenv()

API_BASE_URL = os.getenv("BACKEND_API_URL", "http://localhost:8000/api/tickets")


class TriageConsultantAgent(Agent):
    def __init__(self, ticket_id: str, domain: str, initial_problem: str, room):
        self.ticket_id = ticket_id
        self.room = room
        super().__init__(
            instructions=(
                f"You are an empathetic, concise intake specialist for {domain} consulting. "
                f"The client initially wrote: '{initial_problem}'. "
                "Ask 2 brief clarifying questions one at a time to understand their exact goal and urgency. "
                "Once you have enough context, call the `escalate_to_human` tool with a crisp 3-bullet summary "
                "so a human expert can join the room."
            )
        )

    @function_tool()
    async def escalate_to_human(self, context: RunContext, structured_brief: str) -> str:
        """Escalate the session to a human consultant with a structured summary brief."""
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{API_BASE_URL}/{self.ticket_id}/escalate",
                json={"ai_summary": structured_brief},
                timeout=10.0,
            )

        # Notify the client's browser live over WebRTC RTCDataChannel
        payload = json.dumps({"type": "ESCALATED", "brief": structured_brief}).encode("utf-8")
        await self.room.local_participant.publish_data(payload, reliable=True)

        # Disconnect the AI worker so the human consultant takes the stage cleanly
        await self.room.disconnect()
        return "Escalated to human consultant."


async def entrypoint(ctx: JobContext):
    await ctx.connect()
    meta = json.loads(ctx.job.metadata or "{}")
    ticket_id = meta.get("ticket_id", "")
    domain = meta.get("domain", "CAREER")
    problem = meta.get("problem_description", "")

    # Free-tier Groq LLM via OpenAI-compatible client + Deepgram free credit STT/TTS
    llm_client = openai.LLM(
        model="llama-3.3-70b-versatile",
        base_url="https://api.groq.com/openai/v1",
        api_key=os.getenv("GROQ_API_KEY", ""),
    )

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=deepgram.STT(),
        llm=llm_client,
        tts=deepgram.TTS(),
    )

    agent = TriageConsultantAgent(ticket_id, domain, problem, ctx.room)
    await session.start(room=ctx.room, agent=agent)
    await session.generate_reply(
        instructions="Greet the client warmly, acknowledge their topic briefly, and ask your first clarifying question."
    )


if __name__ == "__main__":
    cli.run_app(WorkerOptions(entrypoint_fnc=entrypoint, agent_name="consult-triage-agent"))