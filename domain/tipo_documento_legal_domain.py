"""Dominio: tipos de documento legal de las empresas proveedoras (catálogo fijo, datos semilla).
Sin FastAPI ni acceso a datos. HU-082 lo usa para validar los documentos que se cargan con la empresa."""


class TipoDocumentoLegal:
    def __init__(self, id_tipo_documento_legal: int, nombre: str, obligatorio: bool = True, estado: str = "activo"):
        self.id_tipo_documento_legal = id_tipo_documento_legal
        self.nombre = nombre
        self.obligatorio = obligatorio
        self.estado = estado

    def es_exigido(self) -> bool:
        return self.obligatorio and self.estado == "activo"
