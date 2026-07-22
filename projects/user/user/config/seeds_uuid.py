from uuid import uuid4


class UserIdSeed:
    id = ''

    def __init__(self):
        self.id = uuid4()


class RoleIdSeed:
    role_super_admin = ''
    role_coordinacion_agenda = ''
    role_admin_institucional = ''
    role_equipo_trabajo = ''
    role_usuario_institucional = ''
    role_invitado = ''
    role_ctd = ''

    def __init__(self):
        self.role_super_admin = uuid4()
        self.role_coordinacion_agenda = uuid4()
        self.role_admin_institucional = uuid4()
        self.role_equipo_trabajo = uuid4()
        self.role_usuario_institucional = uuid4()
        self.role_invitado = uuid4()
        self.role_ctd = uuid4()


class ResourceIdSeed:
    resource_axis = ''
    resource_form = ''
    resource_initiative = ''
    resource_item = ''
    resource_law = ''
    resource_milestone = ''
    resource_oae_follow_up = ''
    resource_phase = ''
    resource_question = ''
    resource_section = ''
    resource_period = ''
    resource_oae_group = ''

    resource_massive_load = ''
    resource_oae_user = ''
    resource_permission = ''
    resource_role = ''
    resource_user = ''
    resource_resource = ''

    resource_authorizer = ''

    resource_document = ''

    resource_identity_provider = ''

    def __init__(self):
        self.resource_axis = uuid4()
        self.resource_form = uuid4()
        self.resource_initiative = uuid4()
        self.resource_item = uuid4()
        self.resource_law = uuid4()
        self.resource_milestone = uuid4()
        self.resource_oae_follow_up = uuid4()
        self.resource_phase = uuid4()
        self.resource_question = uuid4()
        self.resource_section = uuid4()
        self.resource_period = uuid4()
        self.resource_oae_group = uuid4()

        self.resource_massive_load = uuid4()
        self.resource_oae_user = uuid4()
        self.resource_permission = uuid4()
        self.resource_role = uuid4()
        self.resource_user = uuid4()
        self.resource_resource = uuid4()

        self.resource_authorizer = uuid4()

        self.resource_document = uuid4()

        self.resource_identity_provider = uuid4()

class PermissionIdSeed:
    permission_resource_axis_service_follow_up_create = ''
    permission_resource_axis_service_follow_up_read_one = ''
    permission_resource_axis_service_follow_up_read_all = ''
    permission_resource_axis_service_follow_up_update = ''
    permission_resource_axis_service_follow_up_delete = ''
    permission_resource_axis_service_follow_up_report_download = ''
    
    permission_resource_form_service_follow_up_create = ''
    permission_resource_form_service_follow_up_read_one = ''
    permission_resource_form_service_follow_up_read_all = ''
    permission_resource_form_service_follow_up_update = ''
    permission_resource_form_service_follow_up_delete = ''
    permission_resource_form_service_follow_up_report_download = ''

    permission_resource_initiative_service_follow_up_create = ''
    permission_resource_initiative_service_follow_up_read_one = ''
    permission_resource_initiative_service_follow_up_read_all = ''
    permission_resource_initiative_service_follow_up_update = ''
    permission_resource_initiative_service_follow_up_delete = ''
    permission_resource_initiative_service_follow_up_report_download = ''

    permission_resource_item_service_follow_up_create = ''
    permission_resource_item_service_follow_up_read_one = ''
    permission_resource_item_service_follow_up_read_all = ''
    permission_resource_item_service_follow_up_update = ''
    permission_resource_item_service_follow_up_delete = ''
    permission_resource_item_service_follow_up_report_download = ''

    permission_resource_law_service_follow_up_create = ''
    permission_resource_law_service_follow_up_read_one = ''
    permission_resource_law_service_follow_up_read_all = ''
    permission_resource_law_service_follow_up_update = ''
    permission_resource_law_service_follow_up_delete = ''
    permission_resource_law_service_follow_up_report_download = ''

    permission_resource_milestone_service_follow_up_create = ''
    permission_resource_milestone_service_follow_up_read_one = ''
    permission_resource_milestone_service_follow_up_read_all = ''
    permission_resource_milestone_service_follow_up_update = ''
    permission_resource_milestone_service_follow_up_delete = ''
    permission_resource_milestone_service_follow_up_report_download = ''

    permission_resource_oae_follow_up_service_follow_up_create = ''
    permission_resource_oae_follow_up_service_follow_up_read_one = ''
    permission_resource_oae_follow_up_service_follow_up_read_all = ''
    permission_resource_oae_follow_up_service_follow_up_update = ''
    permission_resource_oae_follow_up_service_follow_up_delete = ''
    permission_resource_oae_follow_up_service_follow_up_report_download = ''

    permission_resource_phase_service_follow_up_create = ''
    permission_resource_phase_service_follow_up_read_one = ''
    permission_resource_phase_service_follow_up_read_all = ''
    permission_resource_phase_service_follow_up_update = ''
    permission_resource_phase_service_follow_up_delete = ''
    permission_resource_phase_service_follow_up_report_download = ''

    permission_resource_question_service_follow_up_create = ''
    permission_resource_question_service_follow_up_read_one = ''
    permission_resource_question_service_follow_up_read_all = ''
    permission_resource_question_service_follow_up_update = ''
    permission_resource_question_service_follow_up_delete = ''
    permission_resource_question_service_follow_up_report_download = ''

    permission_resource_section_service_follow_up_create = ''
    permission_resource_section_service_follow_up_read_one = ''
    permission_resource_section_service_follow_up_read_all = ''
    permission_resource_section_service_follow_up_update = ''
    permission_resource_section_service_follow_up_delete = ''
    permission_resource_section_service_follow_up_report_download = ''

    permission_resource_period_service_follow_up_create = ''
    permission_resource_period_service_follow_up_read_one = ''
    permission_resource_period_service_follow_up_read_all = ''
    permission_resource_period_service_follow_up_update = ''
    permission_resource_period_service_follow_up_delete = ''
    permission_resource_period_service_follow_up_report_download = ''

    permission_resource_oae_group_service_follow_up_create = ''
    permission_resource_oae_group_service_follow_up_read_one = ''
    permission_resource_oae_group_service_follow_up_read_all = ''
    permission_resource_oae_group_service_follow_up_update = ''
    permission_resource_oae_group_service_follow_up_delete = ''
    permission_resource_oae_group_service_follow_up_report_download = ''

    permission_resource_massive_load_service_user_create = ''
    permission_resource_massive_load_service_user_read_one = ''
    permission_resource_massive_load_service_user_read_all = ''
    permission_resource_massive_load_service_user_update = ''
    permission_resource_massive_load_service_user_delete = ''

    permission_resource_oae_user_service_user_create = ''
    permission_resource_oae_user_service_user_read_one = ''
    permission_resource_oae_user_service_user_read_all = ''
    permission_resource_oae_user_service_user_update = ''
    permission_resource_oae_user_service_user_delete = ''
    permission_resource_oae_user_service_user_report_download = ''

    permission_resource_permission_service_user_create = ''
    permission_resource_permission_service_user_read_one = ''
    permission_resource_permission_service_user_read_all = ''
    permission_resource_permission_service_user_update = ''
    permission_resource_permission_service_user_delete = ''
    permission_resource_permission_service_user_report_download = ''

    permission_resource_role_service_user_create = ''
    permission_resource_role_service_user_read_one = ''
    permission_resource_role_service_user_read_all = ''
    permission_resource_role_service_user_update = ''
    permission_resource_role_service_user_delete = ''
    permission_resource_role_service_user_report_download = ''

    permission_resource_user_service_user_create = ''
    permission_resource_user_service_user_read_one = ''
    permission_resource_user_service_user_read_all = ''
    permission_resource_user_service_user_update = ''
    permission_resource_user_service_user_delete = ''
    permission_resource_user_service_user_report_download = ''

    permission_resource_resource_service_user_create = ''
    permission_resource_resource_service_user_read_one = ''
    permission_resource_resource_service_user_read_all = ''
    permission_resource_resource_service_user_update = ''
    permission_resource_resource_service_user_delete = ''
    permission_resource_resource_service_report_download = ''


    permission_resource_authorizer_service_authorizer_create = ''
    permission_resource_authorizer_service_authorizer_read_one = ''
    permission_resource_authorizer_service_authorizer_read_all = ''
    permission_resource_authorizer_service_authorizer_update = ''
    permission_resource_authorizer_service_authorizer_delete = ''


    permission_resource_document_service_document_create = ''
    permission_resource_document_service_document_read_one = ''
    permission_resource_document_service_document_read_all = ''
    permission_resource_document_service_document_update = ''
    permission_resource_document_service_document_delete = ''


    permission_resource_identity_provider_service_identity_provider_create = ''
    permission_resource_identity_provider_service_identity_provider_read_one = ''
    permission_resource_identity_provider_service_identity_provider_read_all = ''
    permission_resource_identity_provider_service_identity_provider_update = ''
    permission_resource_identity_provider_service_identity_provider_delete = ''

    def __init__(self):
        self.permission_resource_axis_service_follow_up_create = uuid4()
        self.permission_resource_axis_service_follow_up_read_one = uuid4()
        self.permission_resource_axis_service_follow_up_read_all = uuid4()
        self.permission_resource_axis_service_follow_up_update = uuid4()
        self.permission_resource_axis_service_follow_up_delete = uuid4()
        self.permission_resource_axis_service_follow_up_report_download = uuid4()
    
        self.permission_resource_form_service_follow_up_create = uuid4()
        self.permission_resource_form_service_follow_up_read_one = uuid4()
        self.permission_resource_form_service_follow_up_read_all = uuid4()
        self.permission_resource_form_service_follow_up_update = uuid4()
        self.permission_resource_form_service_follow_up_delete = uuid4()
        self.permission_resource_form_service_follow_up_delete = uuid4()

        self.permission_resource_initiative_service_follow_up_create = uuid4()
        self.permission_resource_initiative_service_follow_up_read_one = uuid4()
        self.permission_resource_initiative_service_follow_up_read_all = uuid4()
        self.permission_resource_initiative_service_follow_up_update = uuid4()
        self.permission_resource_initiative_service_follow_up_delete = uuid4()
        self.permission_resource_initiative_service_follow_up_report_download = uuid4()

        self.permission_resource_item_service_follow_up_create = uuid4()
        self.permission_resource_item_service_follow_up_read_one = uuid4()
        self.permission_resource_item_service_follow_up_read_all = uuid4()
        self.permission_resource_item_service_follow_up_update = uuid4()
        self.permission_resource_item_service_follow_up_delete = uuid4()
        self.permission_resource_item_service_follow_up_report_download = uuid4()

        self.permission_resource_law_service_follow_up_create = uuid4()
        self.permission_resource_law_service_follow_up_read_one = uuid4()
        self.permission_resource_law_service_follow_up_read_all = uuid4()
        self.permission_resource_law_service_follow_up_update = uuid4()
        self.permission_resource_law_service_follow_up_delete = uuid4()
        self.permission_resource_law_service_follow_up_report_download = uuid4()

        self.permission_resource_milestone_service_follow_up_create = uuid4()
        self.permission_resource_milestone_service_follow_up_read_one = uuid4()
        self.permission_resource_milestone_service_follow_up_read_all = uuid4()
        self.permission_resource_milestone_service_follow_up_update = uuid4()
        self.permission_resource_milestone_service_follow_up_delete = uuid4()
        self.permission_resource_milestone_service_follow_up_report_download = uuid4()

        self.permission_resource_oae_follow_up_service_follow_up_create = uuid4()
        self.permission_resource_oae_follow_up_service_follow_up_read_one = uuid4()
        self.permission_resource_oae_follow_up_service_follow_up_read_all = uuid4()
        self.permission_resource_oae_follow_up_service_follow_up_update = uuid4()
        self.permission_resource_oae_follow_up_service_follow_up_delete = uuid4()
        self.permission_resource_oae_follow_up_service_follow_up_report_download = uuid4()

        self.permission_resource_phase_service_follow_up_create = uuid4()
        self.permission_resource_phase_service_follow_up_read_one = uuid4()
        self.permission_resource_phase_service_follow_up_read_all = uuid4()
        self.permission_resource_phase_service_follow_up_update = uuid4()
        self.permission_resource_phase_service_follow_up_delete = uuid4()
        self.permission_resource_phase_service_follow_up_report_download = uuid4()

        self.permission_resource_question_service_follow_up_create = uuid4()
        self.permission_resource_question_service_follow_up_read_one = uuid4()
        self.permission_resource_question_service_follow_up_read_all = uuid4()
        self.permission_resource_question_service_follow_up_update = uuid4()
        self.permission_resource_question_service_follow_up_delete = uuid4()
        self.permission_resource_question_service_follow_up_report_download = uuid4()

        self.permission_resource_section_service_follow_up_create = uuid4()
        self.permission_resource_section_service_follow_up_read_one = uuid4()
        self.permission_resource_section_service_follow_up_read_all = uuid4()
        self.permission_resource_section_service_follow_up_update = uuid4()
        self.permission_resource_section_service_follow_up_delete = uuid4()
        self.permission_resource_section_service_follow_up_report_download = uuid4()

        self.permission_resource_period_service_follow_up_create = uuid4()
        self.permission_resource_period_service_follow_up_read_one = uuid4()
        self.permission_resource_period_service_follow_up_read_all = uuid4()
        self.permission_resource_period_service_follow_up_update = uuid4()
        self.permission_resource_period_service_follow_up_delete = uuid4()
        self.permission_resource_period_service_follow_up_report_download = uuid4()

        self.permission_resource_oae_group_service_follow_up_create = uuid4()
        self.permission_resource_oae_group_service_follow_up_read_one = uuid4()
        self.permission_resource_oae_group_service_follow_up_read_all = uuid4()
        self.permission_resource_oae_group_service_follow_up_update = uuid4()
        self.permission_resource_oae_group_service_follow_up_delete = uuid4()
        self.permission_resource_oae_group_service_follow_up_report_download = uuid4()


        self.permission_resource_massive_load_service_user_create = uuid4()
        self.permission_resource_massive_load_service_user_read_one = uuid4()
        self.permission_resource_massive_load_service_user_read_all = uuid4()
        self.permission_resource_massive_load_service_user_update = uuid4()
        self.permission_resource_massive_load_service_user_delete = uuid4()

        self.permission_resource_oae_user_service_user_create = uuid4()
        self.permission_resource_oae_user_service_user_read_one = uuid4()
        self.permission_resource_oae_user_service_user_read_all = uuid4()
        self.permission_resource_oae_user_service_user_update = uuid4()
        self.permission_resource_oae_user_service_user_delete = uuid4()
        self.permission_resource_oae_user_service_user_report_download = uuid4()

        self.permission_resource_permission_service_user_create = uuid4()
        self.permission_resource_permission_service_user_read_one = uuid4()
        self.permission_resource_permission_service_user_read_all = uuid4()
        self.permission_resource_permission_service_user_update = uuid4()
        self.permission_resource_permission_service_user_delete = uuid4()
        self.permission_resource_permission_service_user_report_download = uuid4()

        self.permission_resource_role_service_user_create = uuid4()
        self.permission_resource_role_service_user_read_one = uuid4()
        self.permission_resource_role_service_user_read_all = uuid4()
        self.permission_resource_role_service_user_update = uuid4()
        self.permission_resource_role_service_user_delete = uuid4()
        self.permission_resource_role_service_user_report_download = uuid4()

        self.permission_resource_user_service_user_create = uuid4()
        self.permission_resource_user_service_user_read_one = uuid4()
        self.permission_resource_user_service_user_read_all = uuid4()
        self.permission_resource_user_service_user_update = uuid4()
        self.permission_resource_user_service_user_delete = uuid4()
        self.permission_resource_user_service_user_report_download = uuid4()

        self.permission_resource_resource_service_user_create = uuid4()
        self.permission_resource_resource_service_user_read_one = uuid4()
        self.permission_resource_resource_service_user_read_all = uuid4()
        self.permission_resource_resource_service_user_update = uuid4()
        self.permission_resource_resource_service_user_delete = uuid4()
        self.permission_resource_resource_service_user_report_download = uuid4()


        self.permission_resource_authorizer_service_authorizer_create = uuid4()
        self.permission_resource_authorizer_service_authorizer_read_one = uuid4()
        self.permission_resource_authorizer_service_authorizer_read_all = uuid4()
        self.permission_resource_authorizer_service_authorizer_update = uuid4()
        self.permission_resource_authorizer_service_authorizer_delete = uuid4()


        self.permission_resource_document_service_document_create = uuid4()
        self.permission_resource_document_service_document_read_one = uuid4()
        self.permission_resource_document_service_document_read_all = uuid4()
        self.permission_resource_document_service_document_update = uuid4()
        self.permission_resource_document_service_document_delete = uuid4()


        self.permission_resource_identity_provider_service_identity_provider_create = uuid4()
        self.permission_resource_identity_provider_service_identity_provider_read_one = uuid4()
        self.permission_resource_identity_provider_service_identity_provider_read_all = uuid4()
        self.permission_resource_identity_provider_service_identity_provider_update = uuid4()
        self.permission_resource_identity_provider_service_identity_provider_delete = uuid4()


userId = UserIdSeed()
roleId = RoleIdSeed()
resourceId = ResourceIdSeed()
permissionId = PermissionIdSeed()
