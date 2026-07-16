"""WebSocket /ws/live — pushes new pending questions to admin panel.

Auth: ?token=<jwt> query param (browsers can't set Authorization header on WS).
Bridge: subscribe to Redis pub/sub channels, forward each message to the socket.
"""
from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, Query, WebSocket, WebSocketDisconnect, status

from app.core.exceptions import UnauthorizedError
from app.core.logging import logger
from app.core.redis_client import Channels, get_redis
from app.core.security import decode_access_token

router = APIRouter(prefix="/ws", tags=["ws"])


@router.websocket("/live")
async def websocket_live(
    websocket: WebSocket,
    token: str = Query(..., min_length=1),
) -> None:
    try:
        decode_access_token(token)
    except UnauthorizedError:
        await websocket.close(code=status.WS_1008_POLICY_VIOLATION)
        return

    await websocket.accept()
    redis = get_redis()
    pubsub = redis.pubsub()
    await pubsub.subscribe(Channels.PENDING_NEW, Channels.PENDING_ANSWERED)

    async def _ping_loop() -> None:
        try:
            while True:
                await asyncio.sleep(30)
                await websocket.send_json({"type": "ping"})
        except (WebSocketDisconnect, RuntimeError):
            return

    ping_task = asyncio.create_task(_ping_loop())
    try:
        async for message in pubsub.listen():
            if message.get("type") != "message":
                continue
            try:
                payload = json.loads(message["data"])
            except (TypeError, ValueError):
                payload = {"raw": str(message.get("data"))}
            envelope = {"channel": message["channel"], "data": payload}
            await websocket.send_json(envelope)
    except WebSocketDisconnect:
        pass
    except Exception as e:
        logger.error(f"ws/live bridge error: {e}")
    finally:
        ping_task.cancel()
        try:
            await pubsub.unsubscribe()
            await pubsub.close()
        except Exception:
            pass
