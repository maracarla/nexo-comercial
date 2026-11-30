from fastapi import FastAPI

from app.web.routes import inicio, salud

app = FastAPI(title="Nexo Comercial")

app.include_router(inicio.router)
app.include_router(salud.router)