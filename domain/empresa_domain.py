"""Dominio: empresa proveedora y sus documentos legales (HU-082). Sin FastAPI ni acceso a datos.
EmpresaCreate = entrada (formulario multipart), EmpresaResponse = salida, Empresa y DocumentoLegal = entidades."""
import re
from dataclasses import dataclass
from datetime import date, datetime
from typing import List

from pydantic import BaseModel, ConfigDict, StrictBytes, StrictInt, StrictStr

from domain.usuario_domain import ahora, iso
from global_exception import DemasiadoGrande, Invalido, MSG_EXTRA, MSG_LARGO, MSG_OBLIGATORIOS, MSG_TIPO

MSG_EXTENSION = "Solo se permiten archivos PDF, JPG o PNG"
MSG_CANTIDAD = "Cada documento debe indicar su tipo y sus fechas"
MSG_TAMANO = "El archivo supera el tamaño máximo de 5 MB"
MSG_NIT = "El NIT no cumple el formato definido"
MSG_CORREO = "El correo de contacto no tiene un formato válido"
MSG_TELEFONO = "El teléfono de contacto no tiene un formato válido"
MSG_VENCIDO = "Uno de los documentos legales está vencido"
MSG_FECHAS = "La fecha de vencimiento debe ser posterior a la de expedición"

EXTENSIONES = (".pdf", ".jpg", ".jpeg", ".png")
TAMANO_MAXIMO = 5 * 1024 * 1024  # 5 MB (valor propuesto)
URL_ALMACENAMIENTO = "https://almacenamiento.gotrip.co/docs"

# Campos del formulario: texto (con su longitud máxima) y listas paralelas a los archivos
CAMPOS_TEXTO = {"razon_social": 200, "nit": 20, "correo_contacto": 150, "telefono_contacto": 20,
                "actividad_economica": 200}
CAMPOS_LISTA = ("documentos", "id_tipos_documento_legal", "fechas_expedicion", "fechas_vencimiento")
CAMPOS = (*CAMPOS_TEXTO, *CAMPOS_LISTA)


@dataclass
class ArchivoRecibido:
    """Archivo del formulario, ya leído por la capa API (nombre y contenido)."""
    nombre: str
    contenido: bytes


class DocumentoLegalCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    nombre_archivo: StrictStr
    contenido: StrictBytes
    id_tipo_documento_legal: StrictInt
    fecha_expedicion: StrictStr
    fecha_vencimiento: StrictStr


class EmpresaCreate(BaseModel):
    """Formulario de POST /api/v1/empresas, ya validado por desde_formulario()."""
    model_config = ConfigDict(extra="forbid")

    razon_social: StrictStr
    nit: StrictStr
    correo_contacto: StrictStr
    telefono_contacto: StrictStr
    actividad_economica: StrictStr
    documentos: List[DocumentoLegalCreate]

    @classmethod
    def desde_formulario(cls, campos: dict) -> "EmpresaCreate":
        """Valida el formulario en este orden: vacío y campos no permitidos, obligatorios, tipo de dato, longitud,
        cantidad de tipos y fechas por archivo, tipo y tamaño de archivo, formatos (NIT, correo, teléfono) y
        fechas de cada documento. `campos` = {nombre: [valores]}; cada valor es texto o ArchivoRecibido."""
        if not campos:
            raise Invalido(MSG_OBLIGATORIOS)
        if any(nombre not in CAMPOS for nombre in campos):
            raise Invalido(MSG_EXTRA)
        valores = {nombre: [v for v in campos.get(nombre, []) if not (isinstance(v, str) and not v.strip())]
                   for nombre in CAMPOS}
        if any(not valores[nombre] for nombre in CAMPOS):
            raise Invalido(MSG_OBLIGATORIOS)

        # Tipo de dato: un solo texto por campo de texto, archivos en «documentos», enteros y fechas en las listas
        for nombre in CAMPOS_TEXTO:
            if len(valores[nombre]) != 1 or not isinstance(valores[nombre][0], str):
                raise Invalido(MSG_TIPO)
        if not all(isinstance(v, ArchivoRecibido) for v in valores["documentos"]):
            raise Invalido(MSG_TIPO)
        listas = {nombre: _separar(valores[nombre]) for nombre in CAMPOS_LISTA[1:]}
        tipos = [_entero(v) for v in listas["id_tipos_documento_legal"]]
        expediciones = [_fecha(v) for v in listas["fechas_expedicion"]]
        vencimientos = [_fecha(v) for v in listas["fechas_vencimiento"]]

        texto = {nombre: valores[nombre][0].strip() for nombre in CAMPOS_TEXTO}
        if any(len(texto[nombre]) > maximo for nombre, maximo in CAMPOS_TEXTO.items()):
            raise Invalido(MSG_LARGO)
        archivos = valores["documentos"]
        nombres = [_nombre_archivo(a.nombre) for a in archivos]
        if any(len(n) > 255 for n in nombres):
            raise Invalido(MSG_LARGO)
        if not len(archivos) == len(tipos) == len(expediciones) == len(vencimientos):
            raise Invalido(MSG_CANTIDAD)
        if any(not n.lower().endswith(EXTENSIONES) for n in nombres):
            raise Invalido(MSG_EXTENSION)
        if any(len(a.contenido) > TAMANO_MAXIMO for a in archivos):
            raise DemasiadoGrande(MSG_TAMANO)

        if re.fullmatch(r"[0-9]{9}-[0-9]", texto["nit"]) is None:
            raise Invalido(MSG_NIT)
        texto["correo_contacto"] = texto["correo_contacto"].lower()
        if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", texto["correo_contacto"]) is None:
            raise Invalido(MSG_CORREO)
        if re.fullmatch(r"\+?[0-9]{7,15}", texto["telefono_contacto"]) is None:
            raise Invalido(MSG_TELEFONO)
        hoy = ahora().date()
        if any(v <= e for e, v in zip(expediciones, vencimientos)):
            raise Invalido(MSG_FECHAS)
        if any(v <= hoy for v in vencimientos):
            raise Invalido(MSG_VENCIDO)

        documentos = [DocumentoLegalCreate(nombre_archivo=n, contenido=a.contenido, id_tipo_documento_legal=t,
                                           fecha_expedicion=e.isoformat(), fecha_vencimiento=v.isoformat())
                      for n, a, t, e, v in zip(nombres, archivos, tipos, expediciones, vencimientos)]
        return cls(**texto, documentos=documentos)


def _separar(valores: list) -> list:
    """Listas paralelas: cada valor llega en su propio campo o separado por comas (así lo envía Swagger)."""
    resultado = []
    for v in valores:
        if not isinstance(v, str):  # un archivo donde va un número o una fecha
            raise Invalido(MSG_TIPO)
        partes = [p.strip() for p in v.split(",")]
        if any(not p for p in partes):
            raise Invalido(MSG_OBLIGATORIOS)
        resultado += partes
    return resultado


def _entero(v: str) -> int:
    if re.fullmatch(r"[0-9]{1,9}", v) is None:
        raise Invalido(MSG_TIPO)
    return int(v)


def _fecha(v: str) -> date:
    """Fecha AAAA-MM-DD (ISO 8601); otro formato o una fecha inexistente es un tipo de dato incorrecto."""
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}", v) is None:
        raise Invalido(MSG_TIPO)
    try:
        return date.fromisoformat(v)
    except ValueError:
        raise Invalido(MSG_TIPO)


def _nombre_archivo(nombre: str) -> str:
    """Solo el nombre, sin la ruta del equipo de quien lo carga."""
    return re.split(r"[\\/]", nombre or "")[-1].strip()


# ── Salida ───────────────────────────────────────────────────────────────────
class DocumentoLegalResponse(BaseModel):
    id_documento_legal: int
    id_tipo_documento_legal: int
    nombre_archivo: str
    url_archivo: str
    fecha_expedicion: str
    fecha_vencimiento: str


class EmpresaResponse(BaseModel):
    id_empresa: int
    razon_social: str
    nit: str
    correo_contacto: str
    telefono_contacto: str
    actividad_economica: str
    habilitada: bool
    estado_verificacion: str
    documentos: List[DocumentoLegalResponse]
    fecha_creacion: str


class RespuestaEmpresa(BaseModel):
    """Envoltorio de la respuesta exitosa de HU-082."""
    mensaje: str
    data: EmpresaResponse
    success: bool


# ── Entidades ────────────────────────────────────────────────────────────────
class DocumentoLegal:
    def __init__(self, id_documento_legal: int, id_empresa: int, id_tipo_documento_legal: int, nombre_archivo: str,
                 contenido: bytes, fecha_expedicion: str, fecha_vencimiento: str):
        self.id_documento_legal = id_documento_legal
        self.id_empresa = id_empresa
        self.id_tipo_documento_legal = id_tipo_documento_legal
        self.nombre_archivo = nombre_archivo
        self.contenido = contenido  # el archivo cargado (almacenamiento en memoria)
        self.url_archivo = f"{URL_ALMACENAMIENTO}/{id_empresa}/{nombre_archivo}"
        self.fecha_expedicion = fecha_expedicion
        self.fecha_vencimiento = fecha_vencimiento

    def to_response(self) -> dict:
        return {"id_documento_legal": self.id_documento_legal, "id_tipo_documento_legal": self.id_tipo_documento_legal,
                "nombre_archivo": self.nombre_archivo, "url_archivo": self.url_archivo,
                "fecha_expedicion": self.fecha_expedicion, "fecha_vencimiento": self.fecha_vencimiento}


class Empresa:
    def __init__(self, id_empresa: int, id_usuario_representante: int, razon_social: str, nit: str,
                 correo_contacto: str, telefono_contacto: str, actividad_economica: str, fecha_creacion: datetime,
                 habilitada: bool = True, estado_verificacion: str = "pendiente"):
        self.id_empresa = id_empresa
        self.id_usuario_representante = id_usuario_representante  # cuenta que la registró
        self.razon_social = razon_social
        self.nit = nit
        self.correo_contacto = correo_contacto
        self.telefono_contacto = telefono_contacto
        self.actividad_economica = actividad_economica
        self.habilitada = habilitada  # RN-03: registro y documentación completos
        self.estado_verificacion = estado_verificacion  # RN-04: publica servicios solo cuando está verificada
        self.documentos: list = []
        self.fecha_creacion = fecha_creacion

    def to_response(self) -> dict:
        return {"id_empresa": self.id_empresa, "razon_social": self.razon_social, "nit": self.nit,
                "correo_contacto": self.correo_contacto, "telefono_contacto": self.telefono_contacto,
                "actividad_economica": self.actividad_economica, "habilitada": self.habilitada,
                "estado_verificacion": self.estado_verificacion,
                "documentos": [d.to_response() for d in self.documentos],
                "fecha_creacion": iso(self.fecha_creacion)}
