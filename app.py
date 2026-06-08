from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.responses import HTMLResponse

from robot import RoboRockRC

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(name)s  %(message)s")
logger = logging.getLogger(__name__)

robot: RoboRockRC | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global robot
    email = os.environ["ROBOROCK_EMAIL"]
    password = os.environ["ROBOROCK_PASSWORD"]
    robot = RoboRockRC(email, password)
    name = await robot.connect()
    logger.info("Ready — connected to: %s", name)
    yield
    await robot.disconnect()
    logger.info("Disconnected")


app = FastAPI(lifespan=lifespan)


@app.get("/", response_class=HTMLResponse)
async def index():
    return HTMLResponse(Path(__file__).parent.joinpath("index.html").read_text())


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    await robot.rc_start()
    await ws.send_text(json.dumps({"type": "status", "msg": "RC mode active"}))
    try:
        while True:
            data = await ws.receive_text()
            msg = json.loads(data)
            match msg.get("type"):
                case "move":
                    await robot.rc_move(float(msg["velocity"]), float(msg["omega"]))
                case "stop":
                    await robot.rc_stop()
                case "arm":
                    action = str(msg["action"])
                    try:
                        await robot.arm(action)
                        await ws.send_text(json.dumps({"type": "arm_result", "ok": True, "action": action}))
                    except Exception as e:
                        logger.warning("Arm command failed (%s): %s", action, e)
                        await ws.send_text(json.dumps({"type": "arm_result", "ok": False, "action": action, "error": str(e)}))
                case "dock":
                    await robot.dock()
                    await ws.send_text(json.dumps({"type": "status", "msg": "Returning to dock"}))
    except WebSocketDisconnect:
        await robot.rc_end()
    except Exception as e:
        logger.error("WebSocket error: %s", e)
        await robot.rc_end()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=8080, reload=False)
