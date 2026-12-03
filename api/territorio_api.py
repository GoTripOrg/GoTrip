"""Capa API: territorios de cobertura. Solo recibe la petición, llama al servicio y devuelve la respuesta.
Los errores los atiende GlobalException (carpeta global_exception)."""
from fastapi import APIRouter, Body, Depends

from api.auth_api import usuario_autenticado
from domain.territorio_domain import RespuestaTerritorio, TerritorioCreate
from global_exception import GlobalException
from repository.territorio_repository import territorio_repository
from service.territorio_services import MSG_EXITO, TerritorioService

router = APIRouter(prefix="/territorios", tags=["MOD-01 · Parámetros y configuración"])
service = TerritorioService(repo=territorio_repository)

MSG_503 = "No fue posible registrar el territorio. Intente de nuevo más tarde"


def administrador_en_sesion(usuario=Depends(usuario_autenticado)):
    """Dependencia: sesión válida (401) y rol Administrador (403), antes de leer el cuerpo."""
    service.verificar_administrador(usuario)
    return usuario


def _ejemplo(summary: str, description: str, value: dict) -> dict:
    return {"summary": summary, "description": description, "value": value}


PAIS = {"tipo": "pais", "codigo": "PE", "nombre": "Perú", "id_territorio_padre": None}
MUNICIPIO = {"tipo": "municipio", "codigo": "68276", "nombre": "Floridablanca", "id_territorio_padre": 3}

# Un ejemplo por cada caso de prueba del documento HU-001 (desplegable «Examples» de Swagger)
EJEMPLOS = {
    "caso_01": _ejemplo("Caso 1 · Registro exitoso de un país (HTTP 201)", "Token del Administrador.", PAIS),
    "caso_02": _ejemplo("Caso 2 · Registro exitoso de un municipio (HTTP 201)",
                        "Token del Administrador. El superior 3 es el departamento de Santander.", MUNICIPIO),
    "caso_05": _ejemplo("Caso 5 · Falta un campo obligatorio (HTTP 400)",
                        "Esperado: HTTP 400 · «Hay campos obligatorios sin diligenciar».",
                        {k: v for k, v in MUNICIPIO.items() if k != "nombre"}),
    "caso_08": _ejemplo("Caso 8 · Tipo de dato incorrecto (HTTP 400)",
                        "Esperado: HTTP 400 · «Uno de los campos tiene un tipo de dato incorrecto».",
                        {**MUNICIPIO, "id_territorio_padre": "abc"}),
    "caso_09": _ejemplo("Caso 9 · Campos no permitidos (HTTP 400)",
                        "Esperado: HTTP 400 · «La petición contiene campos no permitidos».",
                        {**MUNICIPIO, "estado": "inactivo"}),
    "caso_10": _ejemplo("Caso 10 · Longitud máxima (HTTP 400)",
                        "Esperado: HTTP 400 · «Uno de los campos supera la longitud máxima permitida».",
                        {**MUNICIPIO, "nombre": "a" * 101}),
    "caso_11": _ejemplo("Caso 11 · Tipo de territorio no permitido (HTTP 400)",
                        "Esperado: HTTP 400 · «El tipo de territorio no es válido. Escoja país, departamento o "
                        "municipio».", {**MUNICIPIO, "tipo": "vereda"}),
    "caso_12": _ejemplo("Caso 12 · Municipio sin territorio superior (HTTP 400)",
                        "Esperado: HTTP 400 · «El territorio superior es obligatorio para departamentos y municipios».",
                        {**MUNICIPIO, "id_territorio_padre": None}),
    "caso_13": _ejemplo("Caso 13 · País con territorio superior (HTTP 400)",
                        "Esperado: HTTP 400 · «Un país no puede tener territorio superior».",
                        {"tipo": "pais", "codigo": "EC", "nombre": "Ecuador", "id_territorio_padre": 1}),
    "caso_14": _ejemplo("Caso 14 · Superior que no corresponde al tipo (HTTP 400)",
                        "Esperado: HTTP 400 · «El territorio superior no corresponde al tipo de territorio indicado».",
                        {**MUNICIPIO, "id_territorio_padre": 1}),
    "caso_15": _ejemplo("Caso 15 · Territorio superior inexistente (HTTP 404)",
                        "Esperado: HTTP 404 · «El territorio superior indicado no existe».",
                        {**MUNICIPIO, "id_territorio_padre": 9999}),
    "caso_16": _ejemplo("Caso 16 · Código repetido en el tipo (HTTP 409)",
                        "Esperado: HTTP 409 · «El código ya está registrado para ese tipo de territorio».",
                        {"tipo": "municipio", "codigo": "68001", "nombre": "Bucaramanga", "id_territorio_padre": 3}),
}


@router.post(
    "", status_code=201, response_model=RespuestaTerritorio,
    summary="HU-001 · Registrar país, departamento o municipio",
    dependencies=[Depends(GlobalException.exigir_json), Depends(GlobalException.simular_falla(MSG_503))],
)
def registrar_territorio(datos: TerritorioCreate = Body(..., openapi_examples=EJEMPLOS),
                         _administrador=Depends(administrador_en_sesion)):
    """Requiere **token de acceso** del **Administrador** (botón *Authorize*). Registra un país, un departamento
    (su superior es un país) o un municipio (su superior es un departamento), en estado activo."""
    return RespuestaTerritorio(mensaje=MSG_EXITO, data=service.registrar(datos), success=True)
