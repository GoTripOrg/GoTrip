"""Repositorio en memoria de territorios de cobertura (datos semilla). Sin reglas de negocio.
HU-001 (registrar) y HU-002 (consultar) completarán esta entidad con su servicio y su API."""
from typing import Optional

from domain.territorio_domain import Territorio


class TerritorioRepository:
    def __init__(self):
        self._datos: list = []
        self._seed()

    def _seed(self):
        """Territorios del ejemplo de HU-002 (ids 1, 3 y 8). Los demás se registran con HU-001."""
        self._datos = [
            Territorio(1, "pais", "CO", "Colombia"),
            Territorio(3, "departamento", "68", "Santander", 1),
            Territorio(8, "municipio", "68001", "Bucaramanga", 3),
        ]

    def obtener_todos(self) -> list:
        return list(self._datos)

    def obtener_por_id(self, id_territorio: int) -> Optional[Territorio]:
        return next((t for t in self._datos if t.id_territorio == id_territorio), None)


territorio_repository = TerritorioRepository()
