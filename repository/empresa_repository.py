"""Repositorio en memoria de empresas proveedoras y sus documentos legales (HU-082). Sin reglas de negocio."""
import threading
from typing import Optional

from domain.empresa_domain import DocumentoLegal, Empresa


class EmpresaRepository:
    def __init__(self):
        self._lock = threading.Lock()
        self._datos: list = []
        self._siguiente_documento = 1
        self._seed()

    def _seed(self):
        """Sin empresas al iniciar: cada proveedor registra la suya."""
        self._datos = []
        self._siguiente_documento = 1

    def obtener_por_nit(self, nit: str) -> Optional[Empresa]:
        return next((e for e in self._datos if e.nit == nit), None)

    def crear(self, documentos: list, **campos) -> Optional[Empresa]:
        """Guarda la empresa con sus documentos; None si el NIT ya estaba registrado (NIT único)."""
        with self._lock:
            if self.obtener_por_nit(campos["nit"]):
                return None
            empresa = Empresa(id_empresa=len(self._datos) + 1, **campos)
            for d in documentos:
                empresa.documentos.append(DocumentoLegal(id_documento_legal=self._siguiente_documento,
                                                         id_empresa=empresa.id_empresa, **d))
                self._siguiente_documento += 1
            self._datos.append(empresa)
            return empresa


empresa_repository = EmpresaRepository()
