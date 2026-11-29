from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

CARPETA_APP = Path(__file__).parent
plantillas = Jinja2Templates(directory=CARPETA_APP / "templates")

app = FastAPI(title="Nexo Comercial")


@app.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    return plantillas.TemplateResponse(
        request,
        "inicio.html",
        {"titulo": "Nexo Comercial"},
    )


@app.get("/salud")
def salud():
    return {"estado": "ok"}