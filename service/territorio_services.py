"""Servicio de territorios: orquesta dominio + repositorio. No conoce HTTP ni FastAPI."""
from domain.territorio_domain import TerritorioCreate
from domain.usuario_domain import Usuario, ahora
from global_exception import Conflicto, Invalido, NoEncontrado, SinPermiso
from repository.territorio_repository import TerritorioRepository

MSG_EXITO = "Territorio registrado correctamente"
MSG_SIN_PERMISO = "No tiene permiso para registrar territorios"
MSG_SUPERIOR_NO_EXISTE = "El territorio superior indicado no existe"
MSG_SUPERIOR_NO_CORRESPONDE = "El territorio superior no corresponde al tipo de territorio indicado"
MSG_CODIGO_REPETIDO = "El código ya está registrado para ese tipo de territorio"


class TerritorioService:
    def __init__(self, repo: TerritorioRepository):
        self.repo = repo

    def verificar_administrador(self, usuario: Usuario) -> None:
        """Solo una cuenta activa con el rol Administrador registra territorios."""
        if not usuario.es_administrador() or not usuario.esta_activo():
            raise SinPermiso(MSG_SIN_PERMISO)

    def registrar(self, datos: TerritorioCreate) -> dict:
        """HU-001: registra el territorio en estado activo, dentro de la jerarquía país → departamento → municipio."""
        if datos.id_territorio_padre is not None:
            superior = self.repo.obtener_por_id(datos.id_territorio_padre)
            if superior is None:
                raise NoEncontrado(MSG_SUPERIOR_NO_EXISTE)
            if not superior.puede_ser_superior_de(datos.tipo):
                raise Invalido(MSG_SUPERIOR_NO_CORRESPONDE)
        if self.repo.obtener_por_codigo(datos.tipo, datos.codigo):
            raise Conflicto(MSG_CODIGO_REPETIDO)
        territorio = self.repo.crear(tipo=datos.tipo, codigo=datos.codigo, nombre=datos.nombre,
                                     id_territorio_padre=datos.id_territorio_padre, fecha_creacion=ahora())
        if territorio is None:  # otra petición registró el mismo código al mismo tiempo
            raise Conflicto(MSG_CODIGO_REPETIDO)
        return territorio.to_response()
