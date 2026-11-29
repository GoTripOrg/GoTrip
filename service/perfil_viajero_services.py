"""Servicio del perfil del viajero: orquesta dominio + repositorios. No conoce HTTP ni FastAPI."""
from typing import Optional

from domain.perfil_viajero_domain import PerfilViajeroCreate
from domain.usuario_domain import Usuario, ahora
from global_exception import Conflicto, NoEncontrado, SinPermiso
from repository.perfil_viajero_repository import PerfilViajeroRepository
from repository.territorio_repository import TerritorioRepository

MSG_EXITO = "Perfil registrado correctamente"
MSG_SOLO_VIAJERO = "Esta operación solo está disponible para un viajero con cuenta activa en modo viajero"
MSG_PAIS = "El país indicado no existe"
MSG_YA_EXISTE = "El perfil ya está registrado. Use la edición del perfil"


class PerfilViajeroService:
    def __init__(self, repo: PerfilViajeroRepository, repo_territorios: TerritorioRepository):
        self.repo = repo
        self.repo_territorios = repo_territorios

    def verificar_modo_viajero(self, usuario: Usuario, modo_activo: Optional[str]) -> None:
        """Cuenta activa (ya la valida la sesión), con el modo viajero habilitado y la sesión en ese modo."""
        if modo_activo != "viajero" or "viajero" not in usuario.modos_habilitados or not usuario.esta_activo():
            raise SinPermiso(MSG_SOLO_VIAJERO)

    def registrar(self, usuario: Usuario, datos: PerfilViajeroCreate) -> dict:
        """HU-035: registra el único perfil del viajero, asociado a su cuenta."""
        pais = self.repo_territorios.obtener_por_id(datos.id_pais_residencia)
        if pais is None or not pais.es_pais():
            raise NoEncontrado(MSG_PAIS)
        if self.repo.obtener_por_usuario(usuario.id_usuario):
            raise Conflicto(MSG_YA_EXISTE)
        perfil = self.repo.crear(id_usuario=usuario.id_usuario, telefono_contacto=datos.telefono_contacto,
                                 id_pais_residencia=datos.id_pais_residencia,
                                 ciudad_residencia=datos.ciudad_residencia,
                                 fecha_nacimiento=datos.fecha_nacimiento, fecha_creacion=ahora())
        if perfil is None:  # otra petición lo registró al mismo tiempo
            raise Conflicto(MSG_YA_EXISTE)
        return perfil.to_response()
