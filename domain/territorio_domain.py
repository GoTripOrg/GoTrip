"""Dominio: territorios de cobertura (países, departamentos y municipios; catálogo de HU-001/HU-002).
Sin FastAPI ni acceso a datos. HU-035 lo usa para validar el país de residencia del viajero."""
from typing import Optional

TIPOS_TERRITORIO = ("pais", "departamento", "municipio")


class Territorio:
    def __init__(self, id_territorio: int, tipo: str, codigo: str, nombre: str,
                 id_territorio_padre: Optional[int] = None, estado: str = "activo"):
        if tipo not in TIPOS_TERRITORIO:
            raise ValueError("El tipo de territorio no es válido")
        self.id_territorio = id_territorio
        self.tipo = tipo
        self.codigo = codigo
        self.nombre = nombre
        self.id_territorio_padre = id_territorio_padre
        self.estado = estado

    def es_pais(self) -> bool:
        return self.tipo == "pais"
