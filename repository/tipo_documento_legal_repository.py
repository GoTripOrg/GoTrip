"""Repositorio en memoria de tipos de documento legal (catálogo fijo, datos semilla). Sin reglas de negocio."""
from typing import Optional

from domain.tipo_documento_legal_domain import TipoDocumentoLegal


class TipoDocumentoLegalRepository:
    def __init__(self):
        self._datos: list = []
        self._seed()

    def _seed(self):
        """Valores propuestos en HU-082 (por verificar con la fuente oficial); los cuatro son obligatorios."""
        self._datos = [
            TipoDocumentoLegal(1, "Certificado de existencia y representación legal (Cámara de Comercio)"),
            TipoDocumentoLegal(2, "RUT"),
            TipoDocumentoLegal(3, "Documento de identidad del representante legal"),
            TipoDocumentoLegal(4, "Registro Nacional de Turismo (RNT)"),
        ]

    def obtener_por_id(self, id_tipo: int) -> Optional[TipoDocumentoLegal]:
        return next((t for t in self._datos if t.id_tipo_documento_legal == id_tipo), None)

    def obtener_exigidos(self) -> list:
        return [t for t in self._datos if t.es_exigido()]


tipo_documento_legal_repository = TipoDocumentoLegalRepository()
