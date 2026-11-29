"""Capa API: perfil del viajero. Solo recibe la petición, llama al servicio y devuelve la respuesta.
Los errores los atiende GlobalException (carpeta global_exception)."""
from fastapi import APIRouter, Body, Depends

from api.auth_api import sesion_autenticada
from domain.perfil_viajero_domain import PerfilViajeroCreate, RespuestaPerfilViajero
from global_exception import GlobalException
from repository.perfil_viajero_repository import perfil_viajero_repository
from repository.territorio_repository import territorio_repository
from service.perfil_viajero_services import MSG_EXITO, PerfilViajeroService

router = APIRouter(prefix="/viajeros", tags=["MOD-04 · Usuarios y acceso"])
service = PerfilViajeroService(repo=perfil_viajero_repository, repo_territorios=territorio_repository)

MSG_503 = "No fue posible registrar el perfil. Intente de nuevo más tarde"


def viajero_en_sesion(sesion=Depends(sesion_autenticada)):
    """Dependencia: sesión válida (401) y modo viajero con cuenta activa (403), antes de leer el cuerpo."""
    usuario, modo_activo = sesion
    service.verificar_modo_viajero(usuario, modo_activo)
    return usuario


def _ejemplo(summary: str, description: str, value: dict) -> dict:
    return {"summary": summary, "description": description, "value": value}


PERFIL = {"telefono_contacto": "+573001234567", "id_pais_residencia": 1, "ciudad_residencia": "Bucaramanga",
          "fecha_nacimiento": "1998-04-12"}
SIN_TELEFONO = {k: v for k, v in PERFIL.items() if k != "telefono_contacto"}

# Un ejemplo por cada caso de prueba del documento HU-035 (desplegable «Examples» de Swagger)
EJEMPLOS = {
    "caso_01": _ejemplo("Caso 1 · Registro exitoso (HTTP 201)", "Token de Laura (viajera).", PERFIL),
    "caso_02": _ejemplo("Caso 2 · Solo campos obligatorios (HTTP 201)", "Token de Andrés (viajero).",
                        {"telefono_contacto": "3157778899", "id_pais_residencia": 1}),
    "caso_03": _ejemplo("Caso 3 · Campos obligatorios faltantes (HTTP 400)",
                        "Esperado: HTTP 400 · «Hay campos obligatorios sin diligenciar».", SIN_TELEFONO),
    "caso_04": _ejemplo("Caso 4 · Teléfono inválido (HTTP 400)",
                        "Esperado: HTTP 400 · «El teléfono de contacto no tiene un formato válido».",
                        {**PERFIL, "telefono_contacto": "abc"}),
    "caso_05": _ejemplo("Caso 5 · Fecha de nacimiento futura (HTTP 400)",
                        "Esperado: HTTP 400 · «La fecha de nacimiento no es válida. Use el formato AAAA-MM-DD y una "
                        "fecha pasada».", {**PERFIL, "fecha_nacimiento": "2999-01-01"}),
    "caso_08": _ejemplo("Caso 8 · País inexistente (HTTP 404)", "Esperado: HTTP 404 · «El país indicado no existe».",
                        {**PERFIL, "id_pais_residencia": 9999}),
    "caso_13": _ejemplo("Caso 13 · Tipo de dato incorrecto (HTTP 400)",
                        "Esperado: HTTP 400 · «Uno de los campos tiene un tipo de dato incorrecto».",
                        {**PERFIL, "id_pais_residencia": "abc"}),
    "caso_14": _ejemplo("Caso 14 · Campos no permitidos (HTTP 400)",
                        "Esperado: HTTP 400 · «La petición contiene campos no permitidos».", {**PERFIL, "id_usuario": 99}),
    "caso_15": _ejemplo("Caso 15 · Longitud máxima (HTTP 400)",
                        "Esperado: HTTP 400 · «Uno de los campos supera la longitud máxima permitida».",
                        {**PERFIL, "ciudad_residencia": "a" * 101}),
}


@router.post(
    "/me/perfil", status_code=201, response_model=RespuestaPerfilViajero,
    summary="HU-035 · Registrar datos del perfil del viajero",
    dependencies=[Depends(GlobalException.exigir_json), Depends(GlobalException.simular_falla(MSG_503))],
)
def registrar_perfil(datos: PerfilViajeroCreate = Body(..., openapi_examples=EJEMPLOS),
                     usuario=Depends(viajero_en_sesion)):
    """Requiere **token de acceso** de una sesión en **modo viajero** (botón *Authorize*). Registra el único perfil
    del viajero (teléfono de contacto, país y, opcionales, ciudad y fecha de nacimiento)."""
    return RespuestaPerfilViajero(mensaje=MSG_EXITO, data=service.registrar(usuario, datos), success=True)
