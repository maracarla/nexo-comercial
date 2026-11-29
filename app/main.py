from fastapi import FastAPI

from app.web.routes import inicio

app = FastAPI(title="Nexo Comercial")

app.include_router(inicio.router)