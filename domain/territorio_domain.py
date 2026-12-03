"""Dominio: territorios de cobertura (países, departamentos y municipios; HU-001 registra y HU-002 consulta).
Sin FastAPI ni acceso a datos. HU-035 lo usa para validar el país de residencia del viajero.
TerritorioCreate = entrada, TerritorioResponse = salida, Territorio = entidad."""
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator, model_validator

from domain.usuario_domain import ahora, iso

TIPOS_TERRITORIO = ("pais", "departamento", "municipio")
# Tipo que debe tener el territorio superior de cada tipo (un país no tiene superior)
TIPO_SUPERIOR = {"pais": None, "departamento": "pais", "municipio": "departamento"}

MSG_OBLIGATORIOS = "Hay campos obligatorios sin diligenciar"
MSG_TIPO_TERRITORIO = "El tipo de territorio no es válido. Escoja país, departamento o municipio"
MSG_SUPERIOR_OBLIGATORIO = "El territorio superior es obligatorio para departamentos y municipios"
MSG_PAIS_CON_SUPERIOR = "Un país no puede tener territorio superior"


class TerritorioCreate(BaseModel):
    """Cuerpo de POST /api/v1/territorios."""
    model_config = ConfigDict(extra="forbid")

    tipo: Optional[StrictStr] = Field(None, description="pais, departamento o municipio")
    codigo: StrictStr = Field(..., max_length=20, description="Único dentro de su tipo; máximo 20 caracteres")
    nombre: StrictStr = Field(..., max_length=100, description="Máximo 100 caracteres")
    id_territorio_padre: Optional[StrictInt] = Field(
        None, description="Obligatorio para departamento (un país) y municipio (un departamento); nulo para un país")

    @field_validator("codigo", "nombre")
    @classmethod
    def _no_vacio(cls, v):
        if not v.strip():
            raise ValueError(MSG_OBLIGATORIOS)
        return v.strip()

    @model_validator(mode="after")
    def _tipo_y_jerarquia(self):
        """Después de los campos: tipo permitido y territorio superior según el tipo."""
        if self.tipo not in TIPOS_TERRITORIO:
            raise ValueError(MSG_TIPO_TERRITORIO)
        if self.tipo == "pais" and self.id_territorio_padre is not None:
            raise ValueError(MSG_PAIS_CON_SUPERIOR)
        if self.tipo != "pais" and self.id_territorio_padre is None:
            raise ValueError(MSG_SUPERIOR_OBLIGATORIO)
        return self


class TerritorioResponse(BaseModel):
    id_territorio: int
    tipo: str
    codigo: str
    nombre: str
    id_territorio_padre: Optional[int]
    estado: str
    fecha_creacion: str


class RespuestaTerritorio(BaseModel):
    """Envoltorio de la respuesta exitosa de HU-001."""
    mensaje: str
    data: TerritorioResponse
    success: bool


class Territorio:
    def __init__(self, id_territorio: int, tipo: str, codigo: str, nombre: str,
                 id_territorio_padre: Optional[int] = None, estado: str = "activo",
                 fecha_creacion: Optional[datetime] = None):
        if tipo not in TIPOS_TERRITORIO:
            raise ValueError("El tipo de territorio no es válido")
        self.id_territorio = id_territorio
        self.tipo = tipo
        self.codigo = codigo
        self.nombre = nombre
        self.id_territorio_padre = id_territorio_padre
        self.estado = estado
        self.fecha_creacion = fecha_creacion or ahora()

    def es_pais(self) -> bool:
        return self.tipo == "pais"

    def puede_ser_superior_de(self, tipo: str) -> bool:
        """Jerarquía: el país es superior del departamento y el departamento del municipio."""
        return TIPO_SUPERIOR.get(tipo) == self.tipo

    def tiene_codigo(self, tipo: str, codigo: str) -> bool:
        """Mismo tipo y mismo código (sin distinguir mayúsculas)."""
        return self.tipo == tipo and self.codigo.upper() == codigo.upper()

    def to_response(self) -> dict:
        return {"id_territorio": self.id_territorio, "tipo": self.tipo, "codigo": self.codigo, "nombre": self.nombre,
                "id_territorio_padre": self.id_territorio_padre, "estado": self.estado,
                "fecha_creacion": iso(self.fecha_creacion)}
