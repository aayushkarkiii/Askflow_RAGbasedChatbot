import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router
from app.api.agent_routes import router as agent_router


def create_app() -> FastAPI:
    app = FastAPI(title="AskFlow")


    app.add_middleware(
        CORSMiddleware,
        allow_origins=[x.strip() for x in os.getenv("ASKFLOW_CORS_ORIGINS", "").split(",") if x.strip()],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_no_cache_headers(request, call_next):
        response = await call_next(request)
        path = request.url.path
        if path == "/" or path.endswith((".html", ".js", ".css")):
            response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
            response.headers["Pragma"] = "no-cache"
            response.headers["Expires"] = "0"
        return response

    # Include API routes BEFORE mounting static files at `/`.
    # This prevents route matching issues where `/api/*` may be handled by static/fallback.
    app.include_router(router)
    app.include_router(agent_router)
    app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")



    return app



app = create_app()


