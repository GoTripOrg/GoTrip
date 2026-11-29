"""Servicio de usuarios: orquesta dominio + repositorio. No conoce HTTP ni FastAPI."""
from typing import Optional

import bcrypt

from domain.usuario_domain import (ROL_ADMINISTRADOR, AdministradorInicialCreate, AsignarRolRequest, Usuario,
                                   UsuarioCreate, ahora)
from global_exception import Conflicto, Invalido, NoEncontrado, SinPermiso
from repository.rol_repository import RolRepository
from repository.tipo_documento_repository import TipoDocumentoRepository
from repository.usuario_repository import UsuarioRepository


MSG_ADMIN_EXISTE = "Ya existe una cuenta administradora; el registro inicial no está disponible"
# HU-025
MSG_ROL_ASIGNADO = "Rol asignado correctamente"
MSG_SIN_PERMISO_ASIGNAR = "No tiene permiso para asignar roles"
MSG_ASIGNARSE = "No puede asignarse roles a sí mismo"
MSG_USUARIO_NO_EXISTE = "El usuario indicado no existe"
MSG_ROL_NO_EXISTE = "El rol indicado no existe"
MSG_ROL_MODO_USO = "Los roles Viajero y Proveedor los elige el propio usuario y no se asignan"
MSG_CUENTA_INACTIVA = "No se puede asignar un rol a una cuenta inactiva"
MSG_ROL_REPETIDO = "El usuario ya tiene asignado ese rol"


def hash_contrasena(contrasena: str) -> str:
    """La contraseña nunca se guarda en claro: solo su hash bcrypt."""
    return bcrypt.hashpw(contrasena.encode(), bcrypt.gensalt()).decode()


class UsuarioService:
    def __init__(self, repo: UsuarioRepository, repo_tipos: TipoDocumentoRepository,
                 repo_roles: Optional[RolRepository] = None):
        self.repo = repo
        self.repo_tipos = repo_tipos
        self.repo_roles = repo_roles

    # ── HU-025: asignar un rol interno ────────────────────────────────────────
    def asignar_rol(self, administrador: Usuario, id_usuario: int, datos: AsignarRolRequest) -> dict:
        """Asigna un rol interno (el token y el permiso ya se validaron). Los permisos del rol aplican en
        los accesos posteriores del usuario, porque se calculan en cada petición."""
        if administrador.id_usuario == id_usuario:
            raise SinPermiso(MSG_ASIGNARSE)
        usuario = self.repo.obtener_por_id(id_usuario)
        if usuario is None:
            raise NoEncontrado(MSG_USUARIO_NO_EXISTE)
        rol = self.repo_roles.obtener_por_id(datos.id_rol)
        if rol is None:
            raise NoEncontrado(MSG_ROL_NO_EXISTE)
        if not rol.interno:
            raise Invalido(MSG_ROL_MODO_USO)
        if not usuario.esta_activo():
            raise Conflicto(MSG_CUENTA_INACTIVA)
        if usuario.tiene_rol(rol.nombre) or not self.repo.agregar_rol_interno(id_usuario, rol.nombre):
            raise Conflicto(MSG_ROL_REPETIDO)
        roles = [self.repo_roles.obtener_por_nombre(n) for n in usuario.roles_internos]
        return {"id_usuario": usuario.id_usuario,
                "roles_actuales": [{"id_rol": r.id_rol, "nombre": r.nombre}
                                   for r in sorted((r for r in roles if r), key=lambda r: r.id_rol)]}

    def registrar(self, datos: UsuarioCreate) -> dict:
        """HU-022: crea la cuenta en estado activo con el modo elegido."""
        tipo = self.repo_tipos.obtener_por_id(datos.id_tipo_documento)
        if tipo is None:
            raise NoEncontrado("El tipo de documento indicado no existe")
        if not tipo.numero_valido(datos.numero_documento):
            raise Invalido("El número de documento no cumple el formato del tipo de documento")
        if self.repo.obtener_por_correo(datos.correo):  # RN-01
            raise Conflicto("El correo electrónico ya está registrado")
        if self.repo.obtener_por_documento(datos.id_tipo_documento, datos.numero_documento):
            raise Conflicto("El número de documento ya está registrado")
        usuario = self.repo.crear(
            nombres=datos.nombres, apellidos=datos.apellidos, correo=datos.correo,
            id_tipo_documento=datos.id_tipo_documento, numero_documento=datos.numero_documento,
            telefono=datos.telefono, hash_contrasena=hash_contrasena(datos.contrasena),
            modo_uso=datos.modo_uso, fecha_creacion=ahora())
        return usuario.to_response()

    # ── HU-165: cuenta administradora inicial ─────────────────────────────────
    def verificar_registro_inicial_disponible(self) -> None:
        """El registro inicial solo está disponible mientras no exista ningún Administrador."""
        if self.repo.existe_con_rol(ROL_ADMINISTRADOR):
            raise Conflicto(MSG_ADMIN_EXISTE)

    def registrar_administrador_inicial(self, datos: AdministradorInicialCreate) -> dict:
        """HU-165: crea la única cuenta Administrador, activa y sin modos viajero ni proveedor."""
        self.verificar_registro_inicial_disponible()
        tipo = self.repo_tipos.obtener_por_id(datos.id_tipo_documento)
        if tipo is None:
            raise NoEncontrado("El tipo de documento indicado no existe")
        if not tipo.numero_valido(datos.numero_documento):
            raise Invalido("El número de documento no cumple el formato del tipo de documento")
        if (self.repo.obtener_por_correo(datos.correo)  # RN-01
                or self.repo.obtener_por_documento(datos.id_tipo_documento, datos.numero_documento)):
            raise Conflicto("El correo o el número de documento ya están registrados")
        usuario = self.repo.crear_si_no_existe_rol(
            ROL_ADMINISTRADOR,
            nombres=datos.nombres, apellidos=datos.apellidos, correo=datos.correo,
            id_tipo_documento=datos.id_tipo_documento, numero_documento=datos.numero_documento,
            telefono=datos.telefono, hash_contrasena=hash_contrasena(datos.contrasena),
            modo_uso=None, fecha_creacion=ahora())
        if usuario is None:  # otra petición lo creó al mismo tiempo
            raise Conflicto(MSG_ADMIN_EXISTE)
        return usuario.to_response_administrador()
