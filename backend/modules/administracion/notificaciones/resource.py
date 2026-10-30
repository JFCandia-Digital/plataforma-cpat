import logging

from marshmallow import (
    Schema,
    fields,
    validates_schema,
    ValidationError,
    EXCLUDE
    )


class SendAutomaticNotificationSchema(Schema):
    body_parameters = fields.Dict(required=True, data_key='bodyParameters')
    notification_id = fields.Int(required=True, data_key='notificationId')
    recipients = fields.List(fields.String, required=True)
    subject_parameters = fields.Dict(required=True, data_key='subjectParameters')
