"""Repositorio en memoria de perfiles de viajero (HU-035). Sin reglas de negocio."""
import threading
from typing import Optional

from domain.perfil_viajero_domain import PerfilViajero


class PerfilViajeroRepository:
    def __init__(self):
        self._lock = threading.Lock()
        self._datos: list = []
        self._seed()

    def _seed(self):
        """Sin perfiles al iniciar: cada viajero registra el suyo."""
        self._datos = []

    def obtener_por_usuario(self, id_usuario: int) -> Optional[PerfilViajero]:
        return next((p for p in self._datos if p.id_usuario == id_usuario), None)

    def crear(self, **campos) -> Optional[PerfilViajero]:
        """Guarda el perfil; None si la cuenta ya tenía uno (un único perfil por cuenta)."""
        with self._lock:
            if self.obtener_por_usuario(campos["id_usuario"]):
                return None
            perfil = PerfilViajero(**campos)
            self._datos.append(perfil)
            return perfil


perfil_viajero_repository = PerfilViajeroRepository()
