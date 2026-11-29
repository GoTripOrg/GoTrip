"""Dominio: perfil del viajero (HU-035). Sin FastAPI ni acceso a datos.
PerfilViajeroCreate = entrada, PerfilViajeroResponse = salida, PerfilViajero = entidad."""
import re
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, StrictInt, StrictStr, field_validator

from domain.usuario_domain import ahora, iso

MSG_TELEFONO = "El teléfono de contacto no tiene un formato válido"
MSG_FECHA = "La fecha de nacimiento no es válida. Use el formato AAAA-MM-DD y una fecha pasada"


class PerfilViajeroCreate(BaseModel):
    """Cuerpo de POST /api/v1/viajeros/me/perfil."""
    model_config = ConfigDict(extra="forbid")

    telefono_contacto: StrictStr = Field(..., max_length=20, description="Solo dígitos, con indicativo opcional (+57...)")
    id_pais_residencia: StrictInt = Field(..., description="País del catálogo de territorios (1 = Colombia)")
    ciudad_residencia: Optional[StrictStr] = Field(None, max_length=100)
    fecha_nacimiento: Optional[StrictStr] = Field(None, description="AAAA-MM-DD (ISO 8601); no puede ser futura")

    @field_validator("telefono_contacto")
    @classmethod
    def _telefono(cls, v):
        if re.fullmatch(r"\+?[0-9]{7,15}", v.strip()) is None:
            raise ValueError(MSG_TELEFONO)
        return v.strip()

    @field_validator("ciudad_residencia")
    @classmethod
    def _ciudad(cls, v):
        return (v.strip() or None) if v is not None else None

    @field_validator("fecha_nacimiento")
    @classmethod
    def _fecha(cls, v):
        if v is None:
            return None
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", v) is None:
            raise ValueError(MSG_FECHA)
        try:
            fecha = date.fromisoformat(v)
        except ValueError:
            raise ValueError(MSG_FECHA)
        if fecha > ahora().date():
            raise ValueError(MSG_FECHA)
        return v


class PerfilViajeroResponse(BaseModel):
    id_usuario: int
    telefono_contacto: str
    id_pais_residencia: int
    ciudad_residencia: Optional[str]
    fecha_nacimiento: Optional[str]
    fecha_creacion: str


class RespuestaPerfilViajero(BaseModel):
    """Envoltorio de la respuesta exitosa de HU-035."""
    mensaje: str
    data: PerfilViajeroResponse
    success: bool


class PerfilViajero:
    def __init__(self, id_usuario: int, telefono_contacto: str, id_pais_residencia: int,
                 ciudad_residencia: Optional[str], fecha_nacimiento: Optional[str], fecha_creacion: datetime):
        self.id_usuario = id_usuario  # un único perfil por cuenta
        self.telefono_contacto = telefono_contacto
        self.id_pais_residencia = id_pais_residencia
        self.ciudad_residencia = ciudad_residencia
        self.fecha_nacimiento = fecha_nacimiento
        self.fecha_creacion = fecha_creacion

    def to_response(self) -> dict:
        return {"id_usuario": self.id_usuario, "telefono_contacto": self.telefono_contacto,
                "id_pais_residencia": self.id_pais_residencia, "ciudad_residencia": self.ciudad_residencia,
                "fecha_nacimiento": self.fecha_nacimiento, "fecha_creacion": iso(self.fecha_creacion)}
