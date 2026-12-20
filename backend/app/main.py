"""FastAPI application. Owned by Mustafa.

Every router is registered here already, so nobody else needs to edit this file.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.routing import APIRoute

from app.api.routes import auth, clients, dashboard, jobs, preview, sites, videos
from app.core.config import settings


def custom_generate_unique_id(route: APIRoute) -> str:
    # Gives the generated frontend client readable names, e.g. ClientsService.createClient
    return f"{route.tags[0]}-{route.name}" if route.tags else route.name


app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_PREFIX}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.FRONTEND_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, clients, sites, videos, jobs, dashboard, preview):
    app.include_router(module.router, prefix=settings.API_V1_PREFIX)


@app.get(f"{settings.API_V1_PREFIX}/health", tags=["health"])
def health() -> dict[str, str]:
    return {"status": "ok"}
