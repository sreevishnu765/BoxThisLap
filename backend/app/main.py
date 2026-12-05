import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .schedule import get_upcoming_sessions
from .live.client import stream
from .live.state import LiveState

live = LiveState()


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(stream(live))
    yield
    task.cancel()


app = FastAPI(lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"https://.*\.(pages|workers)\.dev|http://localhost:\d+",
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/sessions/upcoming")
def upcoming():
    return get_upcoming_sessions()


@app.get("/api/live")
def get_live():
    return {
        "session": live.state.get("SessionInfo"),
        "status": live.state.get("SessionStatus"),
        "drivers": live.timing_table(),
        **live.extras(),
    }