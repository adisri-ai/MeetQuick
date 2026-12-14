# backend/tests/test_ticket_flow.py
import pytest


@pytest.mark.asyncio
async def test_single_room_ai_to_human_hotswap(async_client, fake_dispatcher):
    # 1. Client raises ticket -> SFU room created & AI agent dispatched immediately
    res = await async_client.post(
        "/api/tickets/",
        json={"client_id": "client-1", "category": "FINANCE", "description": "Portfolio rebalancing help"},
    )
    assert res.status_code == 201
    ticket = res.json()
    assert ticket["status"] == "AI_TRIAGE"
    assert len(fake_dispatcher.dispatched) == 1
    assert fake_dispatcher.dispatched[0]["room_name"] == ticket["room_name"]

    # 2. Client joins SFU room immediately during AI_TRIAGE
    client_join = await async_client.get(
        f"/api/tickets/{ticket['id']}/join",
        params={"user_id": "client-1", "display_name": "Alice"},
    )
    assert client_join.status_code == 200
    client_room = client_join.json()["room_name"]

    # 3. AI Agent calls escalate endpoint
    esc_res = await async_client.post(
        f"/api/tickets/{ticket['id']}/escalate",
        json={"ai_summary": "Client holds 80% tech equities; wants tax-loss harvesting plan."},
    )
    assert esc_res.status_code == 200
    assert esc_res.json()["status"] == "ESCALATED"

    # 4. Human consultant accepts & joins the EXACT SAME SFU room
    acc_res = await async_client.post(
        f"/api/tickets/{ticket['id']}/accept",
        json={"consultant_id": "cfp-42", "consultant_domains": ["FINANCE"]},
    )
    assert acc_res.status_code == 200
    assert acc_res.json()["status"] == "IN_CALL"

    expert_join = await async_client.get(
        f"/api/tickets/{ticket['id']}/join",
        params={"user_id": "cfp-42", "display_name": "Bob CFP"},
    )
    assert expert_join.json()["room_name"] == client_room