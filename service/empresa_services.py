"""Servicio de empresas proveedoras: orquesta dominio + repositorios. No conoce HTTP ni FastAPI."""
from typing import Optional

from domain.empresa_domain import EmpresaCreate
from domain.usuario_domain import Usuario, ahora
from global_exception import Conflicto, Invalido, NoEncontrado, SinPermiso
from repository.empresa_repository import EmpresaRepository
from repository.tipo_documento_legal_repository import TipoDocumentoLegalRepository

MSG_EXITO = "Empresa registrada correctamente"
MSG_SIN_PERMISO = "No tiene permiso para registrar empresas proveedoras"
MSG_TIPO_LEGAL = "El tipo de documento legal indicado no existe"
MSG_FALTAN = "Faltan documentos legales requeridos"
MSG_NIT_REPETIDO = "El NIT ya está registrado"


class EmpresaService:
    def __init__(self, repo: EmpresaRepository, repo_tipos_legales: TipoDocumentoLegalRepository):
        self.repo = repo
        self.repo_tipos_legales = repo_tipos_legales

    def verificar_modo_proveedor(self, usuario: Usuario, modo_activo: Optional[str]) -> None:
        """Cuenta activa (ya la valida la sesión), con el modo proveedor habilitado y la sesión en ese modo."""
        if modo_activo != "proveedor" or "proveedor" not in usuario.modos_habilitados or not usuario.esta_activo():
            raise SinPermiso(MSG_SIN_PERMISO)

    def registrar(self, usuario: Usuario, datos: EmpresaCreate) -> dict:
        """HU-082: registra la empresa con sus documentos legales, habilitada y pendiente de verificación."""
        ids = {d.id_tipo_documento_legal for d in datos.documentos}
        if any(self.repo_tipos_legales.obtener_por_id(i) is None for i in ids):
            raise NoEncontrado(MSG_TIPO_LEGAL)
        if any(t.id_tipo_documento_legal not in ids for t in self.repo_tipos_legales.obtener_exigidos()):
            raise Invalido(MSG_FALTAN)
        if self.repo.obtener_por_nit(datos.nit):
            raise Conflicto(MSG_NIT_REPETIDO)
        documentos = [d.model_dump() for d in datos.documentos]
        empresa = self.repo.crear(documentos=documentos, id_usuario_representante=usuario.id_usuario,
                                  razon_social=datos.razon_social, nit=datos.nit,
                                  correo_contacto=datos.correo_contacto, telefono_contacto=datos.telefono_contacto,
                                  actividad_economica=datos.actividad_economica, fecha_creacion=ahora())
        if empresa is None:  # otra petición registró el mismo NIT al mismo tiempo
            raise Conflicto(MSG_NIT_REPETIDO)
        return empresa.to_response()
