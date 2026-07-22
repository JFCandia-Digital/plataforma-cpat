from marshmallow import Schema, fields, post_load
from flask_smorest.fields import Upload
from models import DocumentModel


class UploadDocumentSchema(Schema):
    file = Upload(required=True)
    user_id = fields.Int()


class DocumentSchema(Schema):
    id = fields.Int(dump_only=True)
    filename = fields.Str(required=True)
    s3_url = fields.Str(required=True)
    user_id = fields.UUID(required=True)

    @post_load
    def make_document(self, data, **kwargs):
        return DocumentModel(**data)
