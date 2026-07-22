from enum import Enum


class RoleEnum(Enum):
    SUPER_ADMIN = 'super_admin'
    COORDINACION_AGENDA = 'coordinacion_agenda'
    ADMINISTRADOR_INSTITUCIONAL = 'administrador_institucional'
    EQUIPO_TRABAJO = 'equipo_trabajo'
    USUARIO_INSTITUCIONAL = 'usuario_institucional'
    INVITADO = 'invitado'


class ResourceEnum:
    # Resource Follow-Up
    AXIS = 'axis'
    FORM = 'form'
    INITIATIVE = 'initiative'
    ITEM = 'item'
    LAW = 'law'
    MILESTONE = 'milestone'
    OAE_FOLLOW_UP = 'oae_follow_up'
    PHASE = 'phase'
    QUESTION = 'question'
    SECTION = 'section'
    PERIOD = 'period'
    OAE_GROUP = 'oae_group'
    PLAN = 'plan'


    # Resource User
    MASSIVE_LOAD = 'massive_load'
    OAE_USER = 'oae_user'
    PERMISSION = 'permission'
    ROLE = 'role'
    USER = 'user'
    RESOURCE = 'resource'
    NOTIFICATIONS = 'notifications'

    # Resource Authorizer
    AUTHORIZER = 'authorizer'

    # Resource Document
    DOCUMENT = 'document'

    # Resource Identity Provider
    IDENTITY_PROVIDER = 'identity_provider'

    REPORT = 'report'


class PermissionEnum:
    CREATE = 'create'
    READ_ONE = 'read_one'
    READ_ALL = 'read_all'
    UPDATE = 'update'
    DELETE = 'delete'
    REPORT_DOWNLOAD = 'report_download'


class ServiceEnum:
    FOLLOW_UP = 'follow_up'
    USER = 'user'
    DOCUMENT = 'document'
    AUTHORIZER = 'authorizer'
    REPORT = 'report'
    IDENTITY_PROVIDER = 'identity_provider'
