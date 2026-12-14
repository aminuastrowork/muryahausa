from pathlib import Path

from httpx import AsyncClient

from app.core.config import Settings, get_settings
from app.core.storage import LocalDiskStorageService, get_storage
from app.seed import SEED_PROMPTS


async def _register(
    client: AsyncClient, handle: str, password: str = "secret123", dialect: str = "kano"
) -> tuple[dict, dict[str, str]]:
    res = await client.post(
        "/v1/auth/register",
        json={
            "handle": handle,
            "password": password,
            "dialect": dialect,
            "age_group": "25-34",
            "consent_tier": "open_cc",
        },
    )
    assert res.status_code == 201, res.text
    body = res.json()
    headers = {"Authorization": f"Bearer {body['access_token']}"}
    return body["user"], headers


async def _create_pending_validation_clip(
    client: AsyncClient,
    headers: dict[str, str],
    dialect: str = "kano",
    domain: str | None = None,
) -> dict:
    params = {}
    if domain:
        params["domain"] = domain
    prompt_res = await client.get("/v1/prompts/next", params=params)
    assert prompt_res.status_code == 200, prompt_res.text
    prompt = prompt_res.json()

    presign_res = await client.post(
        "/v1/clips/presign",
        headers=headers,
        json={
            "prompt_id": prompt["id"],
            "dialect": dialect,
            "consent_tier": "open_cc",
            "content_type": "audio/webm",
        },
    )
    assert presign_res.status_code == 201, presign_res.text
    presign = presign_res.json()

    complete_res = await client.post(
        f"/v1/clips/{presign['clip_id']}/complete",
        headers=headers,
        json={"duration_sec": 4.2},
    )
    assert complete_res.status_code == 200, complete_res.text
    return complete_res.json()


async def test_health_and_seed_catalog(client: AsyncClient) -> None:
    health = await client.get("/v1/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "database": "ok", "storage": "ok"}

    assert len(SEED_PROMPTS) == 30
    for domain in ("general", "fintech", "agri", "health"):
        res = await client.get("/v1/prompts/next", params={"domain": domain})
        assert res.status_code == 200
        assert res.json()["domain"] == domain

    first_fintech = (await client.get("/v1/prompts/next", params={"domain": "fintech"})).json()
    skipped_fintech = (
        await client.get(
            "/v1/prompts/next",
            params={"domain": "fintech", "exclude_prompt_id": first_fintech["id"]},
        )
    ).json()
    assert skipped_fintech["id"] != first_fintech["id"]

    assert (
        Settings(database_url="postgres://u:p@host:5432/db").database_url
        == "postgresql+asyncpg://u:p@host:5432/db"
    )
    assert (
        Settings(database_url="postgresql://u:p@host:5432/db").database_url
        == "postgresql+asyncpg://u:p@host:5432/db"
    )


async def test_auth_register_login_me_and_protected_routes(client: AsyncClient) -> None:
    user, headers = await _register(client, "aminu_auth", "murya2026", "kano")
    assert user["handle"] == "aminu_auth"

    # Duplicate handle blocked
    dup = await client.post(
        "/v1/auth/register",
        json={
            "handle": "aminu_auth",
            "password": "otherpassword",
            "dialect": "kano",
            "age_group": "25-34",
            "consent_tier": "open_cc",
        },
    )
    assert dup.status_code == 409

    # Wrong password rejected
    bad_login = await client.post(
        "/v1/auth/login",
        json={"handle": "aminu_auth", "password": "wrongpassword"},
    )
    assert bad_login.status_code == 401

    # Valid login returns bearer token
    login = await client.post(
        "/v1/auth/login",
        json={"handle": "aminu_auth", "password": "murya2026"},
    )
    assert login.status_code == 200
    assert login.json()["user"]["id"] == user["id"]

    # /v1/auth/me requires valid token
    assert (await client.get("/v1/auth/me")).status_code == 401
    me = await client.get("/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["handle"] == "aminu_auth"

    # Protected clip presign rejects unauthenticated calls
    prompt = (await client.get("/v1/prompts/next")).json()
    unauth_presign = await client.post(
        "/v1/clips/presign",
        json={
            "prompt_id": prompt["id"],
            "dialect": "kano",
            "consent_tier": "open_cc",
            "content_type": "audio/webm",
        },
    )
    assert unauth_presign.status_code == 401


async def test_presign_rejects_unsupported_mime_and_generates_server_key(
    client: AsyncClient,
) -> None:
    _speaker, headers = await _register(client, "aminu_kano")
    prompt = (await client.get("/v1/prompts/next")).json()

    bad_res = await client.post(
        "/v1/clips/presign",
        headers=headers,
        json={
            "prompt_id": prompt["id"],
            "dialect": "kano",
            "consent_tier": "open_cc",
            "content_type": "application/x-msdownload",
        },
    )
    assert bad_res.status_code == 422

    good_res = await client.post(
        "/v1/clips/presign",
        headers=headers,
        json={
            "prompt_id": prompt["id"],
            "dialect": "kano",
            "consent_tier": "open_cc",
            "content_type": "audio/webm;codecs=opus",
        },
    )
    assert good_res.status_code == 201
    data = good_res.json()
    assert data["status"] == "pending_upload"
    assert data["object_key"].startswith("clips/kano/")
    assert data["object_key"].endswith(".webm")
    assert "put=1" in data["upload_url"]


async def test_local_storage_put_complete_and_playback_roundtrip(
    client: AsyncClient, tmp_path: Path
) -> None:
    app = client._transport.app  # type: ignore[attr-defined]
    local_settings = Settings(
        storage_backend="local",
        local_storage_dir=str(tmp_path / "audio_store"),
        public_api_base_url="http://testserver",
    )
    local_storage = LocalDiskStorageService(local_settings)
    app.dependency_overrides[get_settings] = lambda: local_settings
    app.dependency_overrides[get_storage] = lambda: local_storage

    try:
        _speaker, speaker_headers = await _register(client, "local_speaker", dialect="kano")
        _voter, voter_headers = await _register(client, "local_voter", dialect="kano")
        prompt = (await client.get("/v1/prompts/next")).json()

        presign = (
            await client.post(
                "/v1/clips/presign",
                headers=speaker_headers,
                json={
                    "prompt_id": prompt["id"],
                    "dialect": "kano",
                    "consent_tier": "open_cc",
                    "content_type": "audio/webm",
                },
            )
        ).json()

        put_path = presign["upload_url"].replace("http://testserver", "")
        put_res = await client.put(
            put_path,
            content=b"WEBM_FAKE_OPUS_BYTES",
            headers={"Content-Type": "audio/webm"},
        )
        assert put_res.status_code == 204

        complete_res = await client.post(
            f"/v1/clips/{presign['clip_id']}/complete",
            headers=speaker_headers,
            json={"duration_sec": 2.5},
        )
        assert complete_res.status_code == 200

        next_val = await client.get("/v1/clips/validate/next", headers=voter_headers)
        assert next_val.status_code == 200
        audio_path = next_val.json()["audio_url"].replace("http://testserver", "")

        get_res = await client.get(audio_path)
        assert get_res.status_code == 200
        assert get_res.content == b"WEBM_FAKE_OPUS_BYTES"
    finally:
        app.dependency_overrides.pop(get_settings, None)


async def test_two_vote_approve_consensus_and_leaderboard(client: AsyncClient) -> None:
    _speaker, speaker_h = await _register(client, "speaker_1", dialect="kano")
    _voter1, voter1_h = await _register(client, "voter_1", dialect="kano")
    _voter2, voter2_h = await _register(client, "voter_2", dialect="zaria")

    clip = await _create_pending_validation_clip(client, speaker_h, dialect="kano")
    clip_id = clip["id"]

    # Speaker cannot get their own clip to validate
    self_queue = await client.get("/v1/clips/validate/next", headers=speaker_h)
    assert self_queue.status_code == 404

    # Voter 1 fetches and approves
    q1 = await client.get("/v1/clips/validate/next", headers=voter1_h)
    assert q1.status_code == 200
    assert q1.json()["clip_id"] == clip_id

    v1 = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=voter1_h,
        json={"decision": "approve"},
    )
    assert v1.status_code == 200
    assert v1.json()["status"] == "pending_validation"
    assert v1.json()["approve_count"] == 1
    assert v1.json()["consensus_reached"] is False

    # Voter 2 approves -> reaches 2-vote consensus
    v2 = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=voter2_h,
        json={"decision": "approve"},
    )
    assert v2.status_code == 200
    assert v2.json()["status"] == "validated"
    assert v2.json()["approve_count"] == 2
    assert v2.json()["consensus_reached"] is True

    lb = await client.get("/v1/leaderboard")
    assert lb.status_code == 200
    entries = {item["handle"]: item for item in lb.json()}
    assert entries["speaker_1"]["points"] == 10
    assert entries["speaker_1"]["validated_clips"] == 1
    assert entries["voter_1"]["points"] == 2
    assert entries["voter_1"]["votes_cast"] == 1


async def test_duplicate_voter_and_self_vote_prevention(client: AsyncClient) -> None:
    _speaker, speaker_h = await _register(client, "speaker_dup", dialect="sokoto")
    _voter, voter_h = await _register(client, "voter_dup", dialect="sokoto")

    clip = await _create_pending_validation_clip(client, speaker_h, dialect="sokoto")
    clip_id = clip["id"]

    self_vote = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=speaker_h,
        json={"decision": "approve"},
    )
    assert self_vote.status_code == 403

    first_vote = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=voter_h,
        json={"decision": "reject", "reason": "background noise"},
    )
    assert first_vote.status_code == 200
    assert first_vote.json()["reject_count"] == 1

    dup_vote = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=voter_h,
        json={"decision": "reject"},
    )
    assert dup_vote.status_code == 409

    next_q = await client.get("/v1/clips/validate/next", headers=voter_h)
    assert next_q.status_code == 404


async def test_split_vote_resolved_by_third_voter_to_rejected(client: AsyncClient) -> None:
    _speaker, speaker_h = await _register(client, "speaker_split", dialect="engausa")
    _, v1_h = await _register(client, "voter_a")
    _, v2_h = await _register(client, "voter_b")
    _, v3_h = await _register(client, "voter_c")

    clip = await _create_pending_validation_clip(client, speaker_h, dialect="engausa")
    clip_id = clip["id"]

    r1 = await client.post(f"/v1/clips/{clip_id}/vote", headers=v1_h, json={"decision": "approve"})
    assert r1.json()["status"] == "pending_validation"

    r2 = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=v2_h,
        json={"decision": "reject", "reason": "clipped audio"},
    )
    assert r2.status_code == 200
    assert r2.json()["status"] == "pending_validation"
    assert r2.json()["consensus_reached"] is False

    r3 = await client.post(
        f"/v1/clips/{clip_id}/vote",
        headers=v3_h,
        json={"decision": "reject", "reason": "inaudible"},
    )
    assert r3.status_code == 200
    assert r3.json()["status"] == "rejected"
    assert r3.json()["reject_count"] == 2
    assert r3.json()["consensus_reached"] is True
