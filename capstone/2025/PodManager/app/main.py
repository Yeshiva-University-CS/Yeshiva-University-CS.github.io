from fastapi import FastAPI
from app.utils.db import create_db_and_tables
from contextlib import asynccontextmanager
from app.routers import start, stop, deploy

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_db_and_tables()
    yield

app = FastAPI(title="Pod Manager", lifespan=lifespan)


app.include_router(deploy.router)
app.include_router(start.router)
app.include_router(stop.router)

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
