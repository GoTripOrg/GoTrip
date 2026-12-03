"""Repositorio en memoria de territorios de cobertura (datos semilla). Sin reglas de negocio.
HU-001 registra territorios; HU-002 (consultar) completará la entidad con su consulta."""
import threading
from typing import Optional

from domain.territorio_domain import Territorio


class TerritorioRepository:
    def __init__(self):
        self._lock = threading.Lock()
        self._datos: list = []
        self._seed()

    def _seed(self):
        """Territorios del ejemplo de HU-002 (ids 1, 3 y 8). Los demás se registran con HU-001 (desde el id 9)."""
        self._datos = [
            Territorio(1, "pais", "CO", "Colombia"),
            Territorio(3, "departamento", "68", "Santander", 1),
            Territorio(8, "municipio", "68001", "Bucaramanga", 3),
        ]

    def obtener_todos(self) -> list:
        return list(self._datos)

    def obtener_por_id(self, id_territorio: int) -> Optional[Territorio]:
        return next((t for t in self._datos if t.id_territorio == id_territorio), None)

    def obtener_por_codigo(self, tipo: str, codigo: str) -> Optional[Territorio]:
        return next((t for t in self._datos if t.tiene_codigo(tipo, codigo)), None)

    def crear(self, **campos) -> Optional[Territorio]:
        """Guarda el territorio con el siguiente id; None si el código ya existe en su tipo."""
        with self._lock:
            if self.obtener_por_codigo(campos["tipo"], campos["codigo"]):
                return None
            siguiente = max((t.id_territorio for t in self._datos), default=0) + 1
            territorio = Territorio(id_territorio=siguiente, **campos)
            self._datos.append(territorio)
            return territorio


territorio_repository = TerritorioRepository()
