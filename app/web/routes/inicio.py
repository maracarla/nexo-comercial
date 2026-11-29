from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse

from app.web.rendering import templates

router = APIRouter()


@router.get("/", response_class=HTMLResponse)
def inicio(request: Request):
    return templates.TemplateResponse(
        request,
        "inicio.html",
        {"titulo": "Nexo Comercial"},
    )


@router.get("/salud")
def salud():
    return {"estado": "ok"}