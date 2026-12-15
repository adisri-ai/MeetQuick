from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import routes_auth, routes_tickets
from app.api.dependencies import get_user_repository
from app.infrastructure.user_repo import MongoUserRepository


@asynccontextmanager
async def lifespan(app: FastAPI):
    user_repo = get_user_repository()
    if isinstance(user_repo, MongoUserRepository):
        await user_repo.ensure_indexes()
    yield


app = FastAPI(title="MeetQuick API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth.router)
app.include_router(routes_tickets.router)