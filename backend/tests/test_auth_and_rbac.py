import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app


@pytest.mark.asyncio
async def test_register_login_and_username_availability():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # 1. Username is initially available
        res = await client.get("/api/auth/check-username?username=aditya_dev")
        assert res.status_code == 200
        assert res.json()["available"] is True

        # 2. Register a USER account
        reg = await client.post(
            "/api/auth/register",
            json={
                "username": "aditya_dev",
                "email": "aditya@example.com",
                "full_name": "Aditya Sharma",
                "password": "secretpassword",
                "role": "USER",
            },
        )
        assert reg.status_code == 200
        body = reg.json()
        assert body["access_token"]
        assert body["user"]["username"] == "aditya_dev"
        assert body["user"]["role"] == "USER"

        # 3. Duplicate username or email is rejected
        dup = await client.post(
            "/api/auth/register",
            json={
                "username": "aditya_dev",
                "email": "other@example.com",
                "full_name": "Clone",
                "password": "secretpassword",
                "role": "USER",
            },
        )
        assert dup.status_code == 400

        # 4. Availability check now returns False
        res2 = await client.get("/api/auth/check-username?username=aditya_dev")
        assert res2.json()["available"] is False

        # 5. Login via email works
        login = await client.post(
            "/api/auth/login",
            json={"identifier": "aditya@example.com", "password": "secretpassword"},
        )
        assert login.status_code == 200
        assert login.json()["access_token"]


@pytest.mark.asyncio
async def test_public_profile_hides_private_email():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        reg = await client.post(
            "/api/auth/register",
            json={
                "username": "dr_meera",
                "email": "meera.private@example.com",
                "full_name": "Dr. Meera Nair",
                "password": "secretpassword",
                "role": "CONSULTANT",
                "qualified_domains": ["FINANCE"],
            },
        )
        token = reg.json()["access_token"]

        # Public lookup by username must NOT expose email or password
        pub = await client.get("/api/users/dr_meera")
        assert pub.status_code == 200
        pub_data = pub.json()
        assert pub_data["username"] == "dr_meera"
        assert pub_data["full_name"] == "Dr. Meera Nair"
        assert pub_data["qualified_domains"] == ["FINANCE"]
        assert "email" not in pub_data
        assert "hashed_password" not in pub_data

        # Private /me endpoint DOES include email
        me = await client.get("/api/users/me", headers={"Authorization": f"Bearer {token}"})
        assert me.status_code == 200
        assert me.json()["email"] == "meera.private@example.com"


@pytest.mark.asyncio
async def test_rbac_enforcement_and_consultant_domain_settings():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        # Register a USER and a CONSULTANT (initially only qualified for CAREER)
        user_res = await client.post(
            "/api/auth/register",
            json={
                "username": "client_one",
                "email": "client1@example.com",
                "full_name": "Client One",
                "password": "secretpassword",
                "role": "USER",
            },
        )
        user_headers = {"Authorization": f"Bearer {user_res.json()['access_token']}"}

        cons_res = await client.post(
            "/api/auth/register",
            json={
                "username": "expert_one",
                "email": "expert1@example.com",
                "full_name": "Expert One",
                "password": "secretpassword",
                "role": "CONSULTANT",
                "qualified_domains": ["CAREER"],
            },
        )
        cons_headers = {"Authorization": f"Bearer {cons_res.json()['access_token']}"}

        # 1. CONSULTANT cannot raise a ticket (403 Forbidden)
        forbidden_create = await client.post(
            "/api/tickets/",
            headers=cons_headers,
            json={"category": "FINANCE", "description": "Need tax advice"},
        )
        assert forbidden_create.status_code == 403

        # 2. USER can raise a FINANCE ticket
        ticket_res = await client.post(
            "/api/tickets/",
            headers=user_headers,
            json={"category": "FINANCE", "description": "Need tax advice"},
        )
        assert ticket_res.status_code == 201
        ticket_id = ticket_res.json()["id"]

        # 3. USER cannot view escalated queue (403 Forbidden)
        forbidden_queue = await client.get("/api/tickets/escalated", headers=user_headers)
        assert forbidden_queue.status_code == 403

        # Escalate ticket
        await client.post(
            f"/api/tickets/{ticket_id}/escalate",
            json={"ai_summary": "Client needs help with capital gains tax."},
        )

        # 4. Consultant currently only has CAREER -> cannot accept FINANCE ticket
        mismatch_accept = await client.post(
            f"/api/tickets/{ticket_id}/accept",
            headers=cons_headers,
        )
        assert mismatch_accept.status_code == 403

        # 5. Consultant updates settings to add FINANCE
        patch_res = await client.patch(
            "/api/users/me/settings",
            headers=cons_headers,
            json={"qualified_domains": ["CAREER", "FINANCE"], "bio": "CPA & Career Coach"},
        )
        assert patch_res.status_code == 200
        assert "FINANCE" in patch_res.json()["qualified_domains"]

        # 6. Now Consultant can accept the FINANCE ticket
        ok_accept = await client.post(
            f"/api/tickets/{ticket_id}/accept",
            headers=cons_headers,
        )
        assert ok_accept.status_code == 200
        assert ok_accept.json()["assigned_consultant_id"] == "expert_one"