from flask_seeder import Seeder
from models import ResourceModel
from config import resourceId


class Resource(ResourceModel):
    def __init__(self, id=None, name=None):
        self.id = id
        self.name = name

# All seeders inherit from Seeder


resources = [
    {"id": resourceId.resource_axis, "name": "axis"},
    {"id": resourceId.resource_form, "name": "form"},
    {"id": resourceId.resource_initiative, "name": "initiative"},
    {"id": resourceId.resource_item, "name": "item"},
    {"id": resourceId.resource_law, "name": "law"},
    {"id": resourceId.resource_milestone, "name": "milestone"},
    {"id": resourceId.resource_oae_follow_up, "name": "oae_follow_up"},
    {"id": resourceId.resource_phase, "name": "phase"},
    {"id": resourceId.resource_question, "name": "question"},
    {"id": resourceId.resource_section, "name": "section"},
    {"id": resourceId.resource_period, "name": "period"},
    {"id": resourceId.resource_oae_group, "name": "oae_group"},

    {"id": resourceId.resource_massive_load, "name": "massive_load"},
    {"id": resourceId.resource_oae_user, "name": "oae_user"},
    {"id": resourceId.resource_permission, "name": "permission"},
    {"id": resourceId.resource_role, "name": "role"},
    {"id": resourceId.resource_user, "name": "user"},
    {"id": resourceId.resource_resource, "name": "resource"},

    {"id": resourceId.resource_authorizer, "name": "authorizer"},

    {"id": resourceId.resource_document, "name": "document"},

    {"id": resourceId.resource_identity_provider, "name": "identity_provider"},
]


class ResourceSeeder(Seeder):
    def __init__(self, db=None):
        super().__init__(db=db)
        self.priority = 4
    # run() will be called by Flask-Seeder

    def run(self):
        for resource in resources:
            print("Adding resource: %s" % resource)
            resourceModel = Resource(**resource)
            self.db.session.add(resourceModel)
            self.db.session.commit()
