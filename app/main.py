"""Use the integrated routes by default, or explicit routers for module tests."""
import os
from pathlib import Path
from fastapi import FastAPI, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.db import transaction
from app.errors import install_errors
from app.settings import TESTS


def create_app(*routers, profile=None):
    profile = profile or os.environ.get("NEWDOUBAN_PROFILE", "real")
    if profile not in ("real", *TESTS):
        raise ValueError("Unknown application profile")
    instance = FastAPI(title="新豆瓣", docs_url=None, redoc_url=None, openapi_url=None)
    instance.state.profile = profile
    install_errors(instance)

    @instance.get("/health")
    def health(request: Request):
        with transaction(request) as db:
            db.execute("SELECT 1 FROM works LIMIT 1")
            return {"status":"ok","database":"postgresql"}

    if not routers:
        from app.catalog import router as catalog_router
        from app.auth import router as auth_router
        from app.ratings import router as ratings_router
        from app.community import router as community_router
        from app.social import router as social_router

        routers = (catalog_router, auth_router, ratings_router, community_router, social_router)
        web = Path(__file__).with_name("web")
        instance.mount("/assets", StaticFiles(directory=web / "assets"), name="assets")

        @instance.get("/", include_in_schema=False)
        def home():
            return FileResponse(web / "index.html", headers={"Cache-Control": "no-cache"})
    for router in routers:
        instance.include_router(router, prefix="/api")
    return instance


app = create_app()
