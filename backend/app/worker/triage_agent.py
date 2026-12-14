import json
import httpx
from livekit.agents import Agent, AgentServer, AgentSession, JobContext, RunContext, cli
from livekit.agents.llm import function_tool
from livekit.plugins import deepgram, openai, silero

BACKEND_API_URL = "http://localhost:8000"


class TriageConsultantAgent(Agent):
    def __init__(self, ticket_id: str, category: str, initial_issue: str, room_ctx: JobContext) -> None:
        self._ticket_id = ticket_id
        self._room_ctx = room_ctx
        super().__init__(
            instructions=(
                f"You are an empathetic, sharp intake specialist for a {category} consulting platform. "
                f"The client initially submitted: '{initial_issue}'. "
                "Ask 2 to 3 concise, targeted clarifying questions to understand their exact situation, "
                "constraints, and desired outcome. Keep responses under 2 sentences for natural voice flow. "
                "Once you have clear context—or if the user asks to speak to a human immediately—"
                "call the `escalate_to_human` tool with a crisp structured summary for the human expert."
            )
        )

    @function_tool()
    async def escalate_to_human(self, context: RunContext, structured_brief: str) -> str:
        """
        Escalate the ticket to a live human consultant and disconnect the AI agent from the room.
        Args:
            structured_brief: Concise bulleted summary of the client's problem, key facts, and goals.
        """
        async with httpx.AsyncClient() as client:
            await client.post(
                f"{BACKEND_API_URL}/api/tickets/{self._ticket_id}/escalate",
                json={"ai_summary": structured_brief},
                timeout=10.0,
            )

        await self._room_ctx.room.local_participant.publish_data(
            json.dumps({"type": "ESCALATED", "brief": structured_brief}).encode("utf-8"),
            reliable=True,
        )
        await self._room_ctx.room.disconnect()
        return "Escalated to human consultant."


server = AgentServer()


@server.rtc_session(agent_name="consult-triage-agent")
async def entrypoint(ctx: JobContext) -> None:
    meta = json.loads(ctx.job.metadata or "{}")
    ticket_id = meta.get("ticket_id", "")
    category = meta.get("category", "GENERAL")
    initial_issue = meta.get("initial_issue", "")

    await ctx.connect()

    agent = TriageConsultantAgent(
        ticket_id=ticket_id,
        category=category,
        initial_issue=initial_issue,
        room_ctx=ctx,
    )

    session = AgentSession(
        vad=silero.VAD.load(),
        stt=deepgram.STT(),
        llm=openai.LLM(model="gpt-4o-mini"),
        tts=openai.TTS(voice="alloy"),
    )

    await session.start(room=ctx.room, agent=agent)
    await session.generate_reply(
        instructions=f"Greet the client briefly and ask your first clarifying question about: {initial_issue}"
    )


if __name__ == "__main__":
    cli.run_app(server)