"""Capa API: empresas proveedoras. Solo recibe la petición, llama al servicio y devuelve la respuesta.
Los errores los atiende GlobalException (carpeta global_exception)."""
from fastapi import APIRouter, Depends, Request
from starlette.datastructures import UploadFile

from api.auth_api import sesion_autenticada
from domain.empresa_domain import ArchivoRecibido, EmpresaCreate, RespuestaEmpresa
from global_exception import MSG_OBLIGATORIOS, GlobalException, Invalido
from repository.empresa_repository import empresa_repository
from repository.tipo_documento_legal_repository import tipo_documento_legal_repository
from service.empresa_services import MSG_EXITO, EmpresaService

router = APIRouter(prefix="/empresas", tags=["MOD-03 · Proveedores y catálogo de servicios"])
service = EmpresaService(repo=empresa_repository, repo_tipos_legales=tipo_documento_legal_repository)

MSG_503 = "No fue posible registrar la empresa. Intente de nuevo más tarde"


def proveedor_en_sesion(sesion=Depends(sesion_autenticada)):
    """Dependencia: sesión válida (401) y modo proveedor con cuenta activa (403), antes de leer el formulario."""
    usuario, modo_activo = sesion
    service.verificar_modo_proveedor(usuario, modo_activo)
    return usuario


async def leer_formulario(request: Request) -> dict:
    """Formulario multipart → {campo: [valores]}; los archivos se leen completos (texto o ArchivoRecibido)."""
    try:
        formulario = await request.form()
    except Exception:  # cuerpo que no es un formulario multipart válido
        raise Invalido(MSG_OBLIGATORIOS)
    campos: dict = {}
    for nombre, valor in formulario.multi_items():
        if isinstance(valor, UploadFile):
            valor = ArchivoRecibido(nombre=valor.filename or "", contenido=await valor.read())
        campos.setdefault(nombre, []).append(valor)
    return campos


# Formulario que muestra Swagger (Try it out): campos de texto, archivos y listas paralelas a los archivos
_LISTA = "Un valor por archivo, en el mismo orden de «documentos»."
FORMULARIO = {
    "requestBody": {"content": {"multipart/form-data": {"schema": {
        "type": "object",
        "properties": {
            "razon_social": {"type": "string", "description": "Obligatorio. Máximo 200 caracteres."},
            "nit": {"type": "string", "description": "Obligatorio. Formato 999999999-9; único."},
            "correo_contacto": {"type": "string", "description": "Obligatorio. Correo válido."},
            "telefono_contacto": {"type": "string", "description": "Obligatorio. Solo dígitos, indicativo opcional."},
            "actividad_economica": {"type": "string", "description": "Obligatorio. Máximo 200 caracteres."},
            "documentos": {"type": "array", "items": {"type": "string", "format": "binary"},
                           "description": "Obligatorio. Un archivo por documento: PDF, JPG o PNG, máximo 5 MB."},
            "id_tipos_documento_legal": {"type": "array", "items": {"type": "integer"},
                                         "description": "Obligatorio. " + _LISTA + " 1 Cámara de Comercio, 2 RUT, "
                                                        "3 Identidad del representante legal, 4 RNT."},
            "fechas_expedicion": {"type": "array", "items": {"type": "string", "format": "date"},
                                  "description": "Obligatorio. " + _LISTA + " AAAA-MM-DD."},
            "fechas_vencimiento": {"type": "array", "items": {"type": "string", "format": "date"},
                                   "description": "Obligatorio. " + _LISTA + " AAAA-MM-DD; posterior a la "
                                                  "expedición y a hoy."},
        },
    }}}},
}


@router.post(
    "", status_code=201, response_model=RespuestaEmpresa,
    summary="HU-082 · Registrar empresa proveedora con sus documentos legales iniciales", openapi_extra=FORMULARIO,
    dependencies=[Depends(GlobalException.exigir_multipart), Depends(GlobalException.simular_falla(MSG_503))],
)
async def registrar_empresa(request: Request, usuario=Depends(proveedor_en_sesion)):
    """Requiere **token de acceso** de una sesión en **modo proveedor** (botón *Authorize*). Recibe un formulario
    `multipart/form-data` con los datos de la empresa y sus documentos legales (archivos). La empresa queda
    habilitada y con verificación legal `pendiente`."""
    datos = EmpresaCreate.desde_formulario(await leer_formulario(request))
    return RespuestaEmpresa(mensaje=MSG_EXITO, data=service.registrar(usuario, datos), success=True)
