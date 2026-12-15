# backend/tests/test_ticket_flow.py
import pytest


@pytest.mark.asyncio
async def test_single_room_ai_to_human_hotswap(async_client, fake_dispatcher):
    # 0. Register a USER ("alice") and a CONSULTANT ("bob_cfp")
    user_reg = await async_client.post(
        "/api/auth/register",
        json={
            "username": "alice",
            "email": "alice@example.com",
            "full_name": "Alice",
            "password": "password123",
            "role": "USER",
        },
    )
    assert user_reg.status_code == 200
    user_headers = {"Authorization": f"Bearer {user_reg.json()['access_token']}"}

    expert_reg = await async_client.post(
        "/api/auth/register",
        json={
            "username": "bob_cfp",
            "email": "bob@example.com",
            "full_name": "Bob CFP",
            "password": "password123",
            "role": "CONSULTANT",
            "qualified_domains": ["FINANCE"],
        },
    )
    assert expert_reg.status_code == 200
    expert_headers = {"Authorization": f"Bearer {expert_reg.json()['access_token']}"}

    # 1. Client raises ticket -> SFU room created & AI agent dispatched immediately
    res = await async_client.post(
        "/api/tickets/",
        headers=user_headers,
        json={"category": "FINANCE", "description": "Portfolio rebalancing help"},
    )
    assert res.status_code == 201
    ticket = res.json()
    assert ticket["client_id"] == "alice"
    assert ticket["status"] == "AI_TRIAGE"
    assert len(fake_dispatcher.dispatched) == 1
    assert fake_dispatcher.dispatched[0]["room_name"] == ticket["room_name"]

    # 2. Client joins SFU room immediately during AI_TRIAGE
    client_join = await async_client.get(
        f"/api/tickets/{ticket['id']}/join",
        headers=user_headers,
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
        headers=expert_headers,
    )
    assert acc_res.status_code == 200
    assert acc_res.json()["status"] == "IN_CALL"
    assert acc_res.json()["assigned_consultant_id"] == "bob_cfp"

    expert_join = await async_client.get(
        f"/api/tickets/{ticket['id']}/join",
        headers=expert_headers,
    )
    assert expert_join.status_code == 200
    assert expert_join.json()["room_name"] == client_room