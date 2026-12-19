from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import routes_auth, routes_tickets
from app.api.dependencies import get_user_repository
from app.infrastructure.user_repo import MongoUserRepository
from app.core.config import Settings as settings 

@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.use_postgres:
        await get_postgres_db().init_schema()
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