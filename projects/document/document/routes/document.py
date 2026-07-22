import os
import json
from flask import request, jsonify
from flask.views import MethodView
from flask_smorest import Blueprint, abort
from werkzeug.utils import secure_filename
from kafka import KafkaProducer

from config import db, s3
from models import DocumentModel
from dto import DocumentSchema, UploadDocumentSchema
from check_permission import check_permission
import tasks
from flask_celery import get_task_info
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
TOPIC_NAME = "DOCUMENTS_CREATED"
KAFKA_SERVER = "kafka:9092"

producer = KafkaProducer(
    bootstrap_servers=KAFKA_SERVER,
    api_version=(2, 8, 1)
)

blp = Blueprint("Documents", __name__, description="Operations on documents")


@blp.route("/tasks/<task_id>")
class TaskInfo(MethodView):
    def get(self, task_id):
        task_info = get_task_info(task_id)
        return jsonify(task_info)


@blp.route("/upload")
class DocumentUpload(MethodView):
    @check_permission(ResourceEnum.DOCUMENT, f'{ServiceEnum.DOCUMENT}-{PermissionEnum.CREATE}', request)
    @blp.arguments(UploadDocumentSchema, location="files")
    # @blp.response(201, DocumentSchema)
    def post(self, files):
        file = files["file"]
        user_id = request.form.get("user_id")

        if not user_id:
            abort(400, message="user_id is required")

        if file:
            file.filename = secure_filename(file.filename)
            url = upload_file_to_s3(file, os.getenv(("S3_BUCKET_NAME")))
            new_document = DocumentModel(
                filename=file.filename, s3_url=url, user_id=user_id)
            db.session.add(new_document)
            db.session.commit()

            # push data into TEST_TOPIC TOPIC
            payload = {
                "document_id": str(new_document.id),
                "user_id": str(new_document.user_id),
                "filename": new_document.filename,
                "s3_url": new_document.s3_url
            }
            json_payload = json.dumps(payload)
            json_payload = str.encode(json_payload)
            producer.send(TOPIC_NAME, json_payload)
            producer.flush()

            # call celery task
            task = tasks.uploaded_document_task.apply_async(args=[payload])
            return {"task_id": task.id}, 201

        abort(400, message="File is required")


def upload_file_to_s3(file, bucket_name, acl="public-read"):
    """
    Docs: http://boto3.readthedocs.io/en/latest/guide/s3.html
    """
    try:
        s3.upload_fileobj(
            file,
            bucket_name,
            file.filename,
            ExtraArgs={
                "ACL": acl,
                "ContentType": file.content_type  # Set appropriate content type as per the file
            }
        )
    except Exception as e:
        print("Something Happened: ", e)
        return e
    return "{}{}".format(os.getenv("S3_LOCATION"), file.filename)
