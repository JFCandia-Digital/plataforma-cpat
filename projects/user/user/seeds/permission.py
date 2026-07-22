from flask_seeder import Seeder
from models import PermissionModel
from config import permissionId, resourceId


class Permission(PermissionModel):
    def __init__(self, id=None, action=None, resource_id=None):
        self.id = id
        self.action = action
        self.resource_id = resource_id

# All seeders inherit from Seeder


permissions = [
    {"id": permissionId.permission_resource_axis_service_follow_up_create,
        "resource_id": resourceId.resource_axis, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_axis_service_follow_up_read_one,
        "resource_id": resourceId.resource_axis, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_axis_service_follow_up_read_all,
        "resource_id": resourceId.resource_axis, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_axis_service_follow_up_update,
        "resource_id": resourceId.resource_axis, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_axis_service_follow_up_delete,
        "resource_id": resourceId.resource_axis, "action": 'follow_up-delete'},
    
    {"id": permissionId.permission_resource_form_service_follow_up_create,
        "resource_id": resourceId.resource_form, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_form_service_follow_up_read_one,
        "resource_id": resourceId.resource_form, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_form_service_follow_up_read_all,
        "resource_id": resourceId.resource_form, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_form_service_follow_up_update,
        "resource_id": resourceId.resource_form, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_form_service_follow_up_delete,
        "resource_id": resourceId.resource_form, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_initiative_service_follow_up_create,
        "resource_id": resourceId.resource_initiative, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_initiative_service_follow_up_read_one,
        "resource_id": resourceId.resource_initiative, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_initiative_service_follow_up_read_all,
        "resource_id": resourceId.resource_initiative, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_initiative_service_follow_up_update,
        "resource_id": resourceId.resource_initiative, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_initiative_service_follow_up_delete,
        "resource_id": resourceId.resource_initiative, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_item_service_follow_up_create,
        "resource_id": resourceId.resource_item, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_item_service_follow_up_read_one,
        "resource_id": resourceId.resource_item, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_item_service_follow_up_read_all,
        "resource_id": resourceId.resource_item, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_item_service_follow_up_update,
        "resource_id": resourceId.resource_item, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_item_service_follow_up_delete,
        "resource_id": resourceId.resource_item, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_law_service_follow_up_create,
        "resource_id": resourceId.resource_law, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_law_service_follow_up_read_one,
        "resource_id": resourceId.resource_law, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_law_service_follow_up_read_all,
        "resource_id": resourceId.resource_law, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_law_service_follow_up_update,
        "resource_id": resourceId.resource_law, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_law_service_follow_up_delete,
        "resource_id": resourceId.resource_law, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_milestone_service_follow_up_create,
        "resource_id": resourceId.resource_milestone, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_milestone_service_follow_up_read_one,
        "resource_id": resourceId.resource_milestone, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_milestone_service_follow_up_read_all,
        "resource_id": resourceId.resource_milestone, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_milestone_service_follow_up_update,
        "resource_id": resourceId.resource_milestone, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_milestone_service_follow_up_delete,
        "resource_id": resourceId.resource_milestone, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_oae_follow_up_service_follow_up_create,
        "resource_id": resourceId.resource_oae_follow_up, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_oae_follow_up_service_follow_up_read_one,
        "resource_id": resourceId.resource_oae_follow_up, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_oae_follow_up_service_follow_up_read_all,
        "resource_id": resourceId.resource_oae_follow_up, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_oae_follow_up_service_follow_up_update,
        "resource_id": resourceId.resource_oae_follow_up, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_oae_follow_up_service_follow_up_delete,
        "resource_id": resourceId.resource_oae_follow_up, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_phase_service_follow_up_create,
        "resource_id": resourceId.resource_phase, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_phase_service_follow_up_read_one,
        "resource_id": resourceId.resource_phase, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_phase_service_follow_up_read_all,
        "resource_id": resourceId.resource_phase, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_phase_service_follow_up_update,
        "resource_id": resourceId.resource_phase, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_phase_service_follow_up_delete,
        "resource_id": resourceId.resource_phase, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_question_service_follow_up_create,
        "resource_id": resourceId.resource_question, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_question_service_follow_up_read_one,
        "resource_id": resourceId.resource_question, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_question_service_follow_up_read_all,
        "resource_id": resourceId.resource_question, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_question_service_follow_up_update,
        "resource_id": resourceId.resource_question, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_question_service_follow_up_delete,
        "resource_id": resourceId.resource_question, "action": 'follow_up-delete'},

    {"id": permissionId.permission_resource_section_service_follow_up_create,
        "resource_id": resourceId.resource_section, "action": 'follow_up-create'},
    {"id": permissionId.permission_resource_section_service_follow_up_read_one,
        "resource_id": resourceId.resource_section, "action": 'follow_up-read_one'},
    {"id": permissionId.permission_resource_section_service_follow_up_read_all,
        "resource_id": resourceId.resource_section, "action": 'follow_up-read_all'},
    {"id": permissionId.permission_resource_section_service_follow_up_update,
        "resource_id": resourceId.resource_section, "action": 'follow_up-update'},
    {"id": permissionId.permission_resource_section_service_follow_up_delete,
        "resource_id": resourceId.resource_section, "action": 'follow_up-delete'},


    {"id": permissionId.permission_resource_massive_load_service_user_create,
        "resource_id": resourceId.resource_massive_load, "action": 'user-create'},
    {"id": permissionId.permission_resource_massive_load_service_user_read_one,
        "resource_id": resourceId.resource_massive_load, "action": 'user-read_one'},
    {"id": permissionId.permission_resource_massive_load_service_user_read_all,
        "resource_id": resourceId.resource_massive_load, "action": 'user-read_all'},
    {"id": permissionId.permission_resource_massive_load_service_user_update,
        "resource_id": resourceId.resource_massive_load, "action": 'user-update'},
    {"id": permissionId.permission_resource_massive_load_service_user_delete,
        "resource_id": resourceId.resource_massive_load, "action": 'user-delete'},

    {"id": permissionId.permission_resource_oae_user_service_user_create,
        "resource_id": resourceId.resource_oae_user, "action": 'user-create'},
    {"id": permissionId.permission_resource_oae_user_service_user_read_one,
        "resource_id": resourceId.resource_oae_user, "action": 'user-read_one'},
    {"id": permissionId.permission_resource_oae_user_service_user_read_all,
        "resource_id": resourceId.resource_oae_user, "action": 'user-read_all'},
    {"id": permissionId.permission_resource_oae_user_service_user_update,
        "resource_id": resourceId.resource_oae_user, "action": 'user-update'},
    {"id": permissionId.permission_resource_oae_user_service_user_delete,
        "resource_id": resourceId.resource_oae_user, "action": 'user-delete'},

    {"id": permissionId.permission_resource_permission_service_user_create,
        "resource_id": resourceId.resource_permission, "action": 'user-create'},
    {"id": permissionId.permission_resource_permission_service_user_read_one,
        "resource_id": resourceId.resource_permission, "action": 'user-read_one'},
    {"id": permissionId.permission_resource_permission_service_user_read_all,
        "resource_id": resourceId.resource_permission, "action": 'user-read_all'},
    {"id": permissionId.permission_resource_permission_service_user_update,
        "resource_id": resourceId.resource_permission, "action": 'user-update'},
    {"id": permissionId.permission_resource_permission_service_user_delete,
        "resource_id": resourceId.resource_permission, "action": 'user-delete'},

    {"id": permissionId.permission_resource_role_service_user_create,
        "resource_id": resourceId.resource_role, "action": 'user-create'},
    {"id": permissionId.permission_resource_role_service_user_read_one,
        "resource_id": resourceId.resource_role, "action": 'user-read_one'},
    {"id": permissionId.permission_resource_role_service_user_read_all,
        "resource_id": resourceId.resource_role, "action": 'user-read_all'},
    {"id": permissionId.permission_resource_role_service_user_update,
        "resource_id": resourceId.resource_role, "action": 'user-update'},
    {"id": permissionId.permission_resource_role_service_user_delete,
        "resource_id": resourceId.resource_role, "action": 'user-delete'},

    {"id": permissionId.permission_resource_user_service_user_create,
        "resource_id": resourceId.resource_user, "action": 'user-create'},
    {"id": permissionId.permission_resource_user_service_user_read_one,
        "resource_id": resourceId.resource_user, "action": 'user-read_one'},
    {"id": permissionId.permission_resource_user_service_user_read_all,
        "resource_id": resourceId.resource_user, "action": 'user-read_all'},
    {"id": permissionId.permission_resource_user_service_user_update,
        "resource_id": resourceId.resource_user, "action": 'user-update'},
    {"id": permissionId.permission_resource_user_service_user_delete,
        "resource_id": resourceId.resource_user, "action": 'user-delete'},

    {"id": permissionId.permission_resource_resource_service_user_create,
        "resource_id": resourceId.resource_resource, "action": 'user-create'},
    {"id": permissionId.permission_resource_resource_service_user_read_one,
        "resource_id": resourceId.resource_resource, "action": 'user-read_one'},
    {"id": permissionId.permission_resource_resource_service_user_read_all,
        "resource_id": resourceId.resource_resource, "action": 'user-read_all'},
    {"id": permissionId.permission_resource_resource_service_user_update,
        "resource_id": resourceId.resource_resource, "action": 'user-update'},
    {"id": permissionId.permission_resource_resource_service_user_delete,
        "resource_id": resourceId.resource_resource, "action": 'user-delete'},


    {"id": permissionId.permission_resource_authorizer_service_authorizer_create,
        "resource_id": resourceId.resource_authorizer, "action": 'authorizer-create'},
    {"id": permissionId.permission_resource_authorizer_service_authorizer_read_one,
        "resource_id": resourceId.resource_authorizer, "action": 'authorizer-read_one'},
    {"id": permissionId.permission_resource_authorizer_service_authorizer_read_all,
        "resource_id": resourceId.resource_authorizer, "action": 'authorizer-read_all'},
    {"id": permissionId.permission_resource_authorizer_service_authorizer_update,
        "resource_id": resourceId.resource_authorizer, "action": 'authorizer-update'},
    {"id": permissionId.permission_resource_authorizer_service_authorizer_delete,
        "resource_id": resourceId.resource_authorizer, "action": 'authorizer-delete'},


    {"id": permissionId.permission_resource_document_service_document_create,
        "resource_id": resourceId.resource_document, "action": 'document-create'},
    {"id": permissionId.permission_resource_document_service_document_read_one,
        "resource_id": resourceId.resource_document, "action": 'document-read_one'},
    {"id": permissionId.permission_resource_document_service_document_read_all,
        "resource_id": resourceId.resource_document, "action": 'document-read_all'},
    {"id": permissionId.permission_resource_document_service_document_update,
        "resource_id": resourceId.resource_document, "action": 'document-update'},
    {"id": permissionId.permission_resource_document_service_document_delete,
        "resource_id": resourceId.resource_document, "action": 'document-delete'},


    {"id": permissionId.permission_resource_identity_provider_service_identity_provider_create,
        "resource_id": resourceId.resource_identity_provider, "action": 'identity_provider-create'},
    {"id": permissionId.permission_resource_identity_provider_service_identity_provider_read_one,
        "resource_id": resourceId.resource_identity_provider, "action": 'identity_provider-read_one'},
    {"id": permissionId.permission_resource_identity_provider_service_identity_provider_read_all,
        "resource_id": resourceId.resource_identity_provider, "action": 'identity_provider-read_all'},
    {"id": permissionId.permission_resource_identity_provider_service_identity_provider_update,
        "resource_id": resourceId.resource_identity_provider, "action": 'identity_provider-update'},
    {"id": permissionId.permission_resource_identity_provider_service_identity_provider_delete,
        "resource_id": resourceId.resource_identity_provider, "action": 'identity_provider-delete'},
]


class PermissionSeeder(Seeder):
    def __init__(self, db=None):
        super().__init__(db=db)
        self.priority = 5
    # run() will be called by Flask-Seeder

    def run(self):
        for permission in permissions:
            print("Adding permission: %s" % permission)
            permissionModel = Permission(**permission)
            self.db.session.add(permissionModel)
            self.db.session.commit()
