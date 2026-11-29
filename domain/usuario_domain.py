"""Dominio: cuenta de usuario (HU-022). Sin FastAPI ni acceso a datos.
UsuarioCreate = entrada, UsuarioResponse = salida, Usuario = entidad con sus reglas."""
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, StrictBool, StrictInt, StrictStr, field_validator, model_validator

from global_exception import MSG_OBLIGATORIOS, MSG_TIPO

MSG_MODO = "El modo de uso no es válido. Escoja viajero o proveedor"
MSG_CORREO = "El correo electrónico no tiene un formato válido"
MSG_CLAVE = "La contraseña no cumple la política de seguridad"
MSG_ACEPTA = "Debe aceptar el tratamiento de datos personales para registrarse"
MODOS_USO = ("viajero", "proveedor")
ZONA = timezone(timedelta(hours=-5))  # hora de Colombia


def ahora() -> datetime:
    return datetime.now(ZONA).replace(tzinfo=None, microsecond=0)


def iso(valor: Optional[datetime]) -> Optional[str]:
    """ISO 8601 con desfase, p. ej. 2026-11-12T19:30:00-05:00."""
    return None if valor is None else valor.replace(tzinfo=ZONA).isoformat()


MAX_BYTES_CONTRASENA = 72  # límite de bcrypt para generar el hash


def politica_contrasena(c: str) -> bool:
    """Valor inicial propuesto: mínimo 8 caracteres, con mayúscula, minúscula y número,
    y como máximo 72 bytes (lo que admite bcrypt)."""
    return (8 <= len(c) and len(c.encode()) <= MAX_BYTES_CONTRASENA
            and any(x.isupper() for x in c) and any(x.islower() for x in c) and any(x.isdigit() for x in c))


class UsuarioCreate(BaseModel):
    """Cuerpo de POST /api/v1/usuarios/registro."""
    model_config = ConfigDict(extra="forbid")

    modo_uso: StrictStr = Field(..., description="`viajero` o `proveedor`")
    nombres: StrictStr = Field(..., max_length=100)
    apellidos: StrictStr = Field(..., max_length=100)
    correo: StrictStr = Field(..., max_length=150)
    id_tipo_documento: StrictInt = Field(..., description="Debe existir en el catálogo (HU-006)")
    numero_documento: StrictStr = Field(..., max_length=30)
    telefono: StrictStr = Field(..., max_length=20, description="Solo dígitos, con indicativo opcional")
    contrasena: StrictStr = Field(..., max_length=128, description="Mínimo 8 caracteres, con mayúscula, minúscula y número")
    acepta_tratamiento_datos: StrictBool = Field(..., description="Debe ser `true`")

    @field_validator("modo_uso")
    @classmethod
    def _modo(cls, v):
        if v not in MODOS_USO:
            raise ValueError(MSG_MODO)
        return v

    @field_validator("nombres", "apellidos", "numero_documento", "telefono", "contrasena")
    @classmethod
    def _no_vacio(cls, v):
        if not v.strip():
            raise ValueError(MSG_OBLIGATORIOS)
        return v

    @field_validator("nombres", "apellidos")
    @classmethod
    def _limpiar(cls, v):
        return v.strip()

    @field_validator("correo")
    @classmethod
    def _correo(cls, v):
        v = v.strip().lower()
        if not v:
            raise ValueError(MSG_OBLIGATORIOS)
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", v) is None:
            raise ValueError(MSG_CORREO)
        return v

    @field_validator("telefono")
    @classmethod
    def _telefono(cls, v):
        if re.fullmatch(r"\+?[0-9]{7,15}", v.strip()) is None:
            raise ValueError(MSG_TIPO)  # la HU no define mensaje propio para el teléfono
        return v.strip()

    @field_validator("contrasena")
    @classmethod
    def _clave(cls, v):
        if not politica_contrasena(v):
            raise ValueError(MSG_CLAVE)
        return v

    @field_validator("acepta_tratamiento_datos")
    @classmethod
    def _acepta(cls, v):
        if v is not True:
            raise ValueError(MSG_ACEPTA)
        return v


class UsuarioResponse(BaseModel):
    """Datos que devuelve la API (nunca la contraseña)."""
    id_usuario: int
    nombres: str
    apellidos: str
    correo: str
    modo_uso: str
    estado: str
    fecha_creacion: str


class RespuestaRegistro(BaseModel):
    """Envoltorio de la respuesta exitosa de HU-022."""
    mensaje: str
    data: UsuarioResponse
    success: bool


# ── HU-165: cuenta administradora inicial ────────────────────────────────────
ROL_ADMINISTRADOR = "Administrador"


def _texto_obligatorio(v: str) -> str:
    if not v.strip():
        raise ValueError(MSG_OBLIGATORIOS)
    return v.strip()


def _correo_valido(v: str) -> str:
    v = v.strip().lower()
    if not v:
        raise ValueError(MSG_OBLIGATORIOS)
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", v) is None:
        raise ValueError(MSG_CORREO)
    return v


class AdministradorInicialCreate(BaseModel):
    """Cuerpo de POST /api/v1/administrador-inicial. Sin modo de uso ni rol: el sistema asigna el rol Administrador."""
    model_config = ConfigDict(extra="forbid")

    nombres: StrictStr = Field(..., max_length=100)
    apellidos: StrictStr = Field(..., max_length=100)
    correo: StrictStr = Field(..., max_length=150)
    id_tipo_documento: StrictInt = Field(..., description="Debe existir en el catálogo (HU-006)")
    numero_documento: StrictStr = Field(..., max_length=30)
    telefono: StrictStr = Field(..., max_length=20, description="Solo dígitos, con indicativo opcional")
    contrasena: StrictStr = Field(..., max_length=128, description="Mínimo 8 caracteres, con mayúscula, minúscula y número")

    @field_validator("nombres", "apellidos", "numero_documento")
    @classmethod
    def _no_vacio(cls, v):
        return _texto_obligatorio(v)

    @field_validator("correo")
    @classmethod
    def _correo(cls, v):
        return _correo_valido(v)

    @field_validator("telefono")
    @classmethod
    def _telefono(cls, v):
        v = _texto_obligatorio(v)
        if re.fullmatch(r"\+?[0-9]{7,15}", v) is None:
            raise ValueError(MSG_TIPO)  # la HU no define mensaje propio para el teléfono
        return v

    @field_validator("contrasena")
    @classmethod
    def _clave(cls, v):
        if not v.strip():
            raise ValueError(MSG_OBLIGATORIOS)
        if not politica_contrasena(v):
            raise ValueError(MSG_CLAVE)
        return v


class AdministradorResponse(BaseModel):
    """Datos de la cuenta administradora (nunca la contraseña)."""
    id_usuario: int
    nombres: str
    apellidos: str
    correo: str
    rol: str
    estado: str
    fecha_creacion: str


class RespuestaAdministrador(BaseModel):
    """Envoltorio de la respuesta exitosa de HU-165."""
    mensaje: str
    data: AdministradorResponse
    success: bool


# ── HU-025: asignar un rol interno a un usuario ──────────────────────────────
MSG_FALTA_ROL = "Debe indicar el rol que desea asignar"


class AsignarRolRequest(BaseModel):
    """Cuerpo de POST /api/v1/usuarios/{id_usuario}/roles."""
    model_config = ConfigDict(extra="forbid")

    id_rol: StrictInt = Field(..., description="Rol interno: 3 Administrador, 4 Gestor de soporte, 5 Verificador legal, "
                                                "6 Aprobador de liquidaciones o 7 Moderador de reseñas")

    @model_validator(mode="before")
    @classmethod
    def _rol_presente(cls, datos):
        if isinstance(datos, dict) and "id_rol" not in datos:
            raise ValueError(MSG_FALTA_ROL)
        return datos


class RolAsignado(BaseModel):
    id_rol: int
    nombre: str


class AsignacionResponse(BaseModel):
    id_usuario: int
    roles_actuales: list[RolAsignado]


class RespuestaAsignacion(BaseModel):
    """Envoltorio de la respuesta exitosa de HU-025."""
    mensaje: str
    data: AsignacionResponse
    success: bool


class Usuario:
    def __init__(self, id_usuario: int, nombres: str, apellidos: str, correo: str, id_tipo_documento: int,
                 numero_documento: str, telefono: str, hash_contrasena: str, modo_uso: Optional[str],
                 fecha_creacion: datetime, estado: str = "activo", roles_internos: Optional[list] = None):
        self.id_usuario = id_usuario
        self.nombres = nombres
        self.apellidos = apellidos
        self.correo = correo
        self.id_tipo_documento = id_tipo_documento
        self.numero_documento = numero_documento
        self.telefono = telefono
        self.hash_contrasena = hash_contrasena
        self.modo_uso = modo_uso
        self.modos_habilitados = [modo_uso] if modo_uso else []
        self.roles_internos = list(roles_internos or [])  # p. ej. "Gestor de soporte"; no son modos de uso
        self.estado = estado
        self.fecha_creacion = fecha_creacion

    def esta_activo(self) -> bool:
        """RN-02: solo una cuenta activa puede autenticarse."""
        return self.estado == "activo"

    def tiene_rol_interno(self) -> bool:
        return bool(self.roles_internos)

    def es_administrador(self) -> bool:
        return ROL_ADMINISTRADOR in self.roles_internos

    def tiene_rol(self, nombre: str) -> bool:
        return nombre in self.roles_internos

    def to_response_administrador(self) -> dict:
        """HU-165: datos básicos de la cuenta administradora."""
        return {"id_usuario": self.id_usuario, "nombres": self.nombres, "apellidos": self.apellidos,
                "correo": self.correo, "rol": ROL_ADMINISTRADOR, "estado": self.estado,
                "fecha_creacion": iso(self.fecha_creacion)}

    def to_response(self) -> dict:
        return {"id_usuario": self.id_usuario, "nombres": self.nombres, "apellidos": self.apellidos,
                "correo": self.correo, "modo_uso": self.modo_uso, "estado": self.estado,
                "fecha_creacion": iso(self.fecha_creacion)}
