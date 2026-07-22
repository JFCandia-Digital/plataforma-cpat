import logging
from flask import request, jsonify
from flask.views import MethodView
from check_permission import check_permission
from flask_smorest import Blueprint, abort
from roles_and_permissions.roles_permissions import ResourceEnum, PermissionEnum, ServiceEnum
from config.db import db
from models import AutoNotificationModel,UsersOaesRoles, UserModel, NotificationsModel, RecipientsModel
from dto import AutoNotificationSchema, NotificationsSchema
from notifications.auto_notification import send_auto_notification
import os
from notifications.auto_notification import send_auto_notification
from sqlalchemy import or_,  create_engine, text
from dotenv import load_dotenv
from uuid import UUID

blp = Blueprint("Notifications", __name__, description="Notifications")


@blp.route("/entity/automatic_notifications/<string:law_id>")
class NotificationsCollection(MethodView):
    @check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, AutoNotificationSchema(many=True))
    def get(self, law_id):
        try:
            notifications = AutoNotificationModel.query.filter_by(law_id=law_id).all()
            if not notifications:
                return jsonify([]), 200
            return jsonify([n.to_dict() for n in notifications]), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/automatic_notifications/<string:auto_notification_id>")
class NotificationsCollection(MethodView):
    @check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.UPDATE}', request)
    #@blp.arguments(AutoNotificationSchema)
    @blp.response(200, AutoNotificationSchema)
    def put(self, auto_notification_id):
        try:
            body = request.get_json()
            body['updated_by'] = request.headers["X-User-Id"]
            notification = AutoNotificationModel.query.get_or_404(auto_notification_id)
            for column in AutoNotificationModel.__table__.columns:
                field = column.name
                if field in body:
                    setattr(notification, field, body[field])
            db.session.commit()
            return jsonify({"message": "Notification updated successfully."}), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/automatic_notifications/send")
class SendNotificationResource(MethodView):
    @blp.response(200)
    def post(self):
        try:
            notification = request.get_json()
            users = (
                db.session.query(UserModel, UsersOaesRoles.oae_id)
                .join(UsersOaesRoles, UsersOaesRoles.user_id == UserModel.id)
                .filter(UsersOaesRoles.oae_id.in_(notification['oaes']))
                .distinct()
                .all()
            )
            for user, oae_id in users:
                full_name = user.nombres.strip()
                if user.apellido_paterno:
                    full_name += f" {user.apellido_paterno.strip()}"
                notification['recipients'] = [user.email]
                notification['bodyParameters']['name'] = full_name
                #notification['recipients'] = ["marie.hv2206@gmail.com","ctroncoso@digital.gob.cl", "amora@digital.gob.cl"]
                send_auto_notification(notification)
                #break
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/notifications/<string:law_id>")
class NotificationsCollection(MethodView):
    @check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, NotificationsSchema(many=True))
    def get(self, law_id):
        try:
            notifications = NotificationsModel.query.filter_by(law_id=law_id).all()
            if not notifications:
                return jsonify({"message": "There are no notifications for those laws."}), 200

            user_ids = list({n.created_by for n in notifications if n.created_by})
            users = UserModel.query.filter(UserModel.id.in_(user_ids)).all()
            user_map = {str(u.id): u.nombres for u in users}

            result = [{
                "id": notif.id,
                "subject": notif.subject,
                "body": notif.body,
                "created_at": notif.created_at.split(' ')[0],
                "user": user_map.get(str(notif.created_by), None)
            } for notif in notifications]
            return jsonify(result), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/notifications_details")
class NotificationsCollection(MethodView):
    @check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.response(200)
    def post(self):
        try:
            form_data  = request.get_json().get('formData', {})
            role_ids   = [role['id'] for role in form_data.get('roles', [])]
            role_names = [role['name'] for role in form_data.get('roles', [])]
            user_id    = request.headers.get("X-User-Id")
            law_obj    = form_data.get('law', {})
            law_id     = law_obj.get('law', {}).get('id')
            law_name   = law_obj.get('law', {}).get('name')
            users = (
                db.session.query(UserModel.id, UserModel.email, UserModel.nombres, UsersOaesRoles.oae_id)
                .join(UsersOaesRoles, UsersOaesRoles.user_id == UserModel.id)
                .filter(UsersOaesRoles.role_id.in_(role_ids))
                .distinct()
                .all()
            )
            oae_ids = [UUID(str(u.oae_id)) for u in users if u.oae_id is not None]

            load_dotenv()
            db_url_follow = os.getenv("DATABASE_URL_FOLLOW")
            engine_follow = create_engine(db_url_follow)

            with engine_follow.connect() as conn:
                subgroup_stmt = text("""
                    SELECT oae_id, subgroup_id 
                    FROM oae_subgroup 
                    WHERE oae_id = ANY(:oae_ids)
                """)
                subgroup_rows = conn.execute(subgroup_stmt, {"oae_ids": oae_ids}).fetchall()
                subgroup_ids = [UUID(str(row[1])) for row in subgroup_rows]

                law_stmt = text("""
                    SELECT id, law_id 
                    FROM subgroup 
                    WHERE id = ANY(:subgroup_ids)
                """)
                law_rows = conn.execute(law_stmt, {"subgroup_ids": subgroup_ids}).fetchall()
                valid_subgroup_ids = {str(r[0]) for r in law_rows if str(r[1]) == law_id}
                valid_oae_ids = {str(r[0]) for r in subgroup_rows if str(r[1]) in valid_subgroup_ids}

            filtered_users = [
                {'id': str(u.id), 'email': u.email, 'name': u.nombres}
                for u in users if str(u.oae_id) in valid_oae_ids
            ]
            unique_users_by_email = {user['email']: user for user in filtered_users}
            filtered_users = list(unique_users_by_email.values())

            result = {
                'users': filtered_users,
                'subject': form_data.get('subject'),
                'content': form_data.get('content'),
                'user': db.session.query(UserModel.nombres).filter_by(id=user_id).scalar(),
                'law': law_name,
                'law_id': law_id,
                'profiles': role_names,
                'user_id': user_id,
            }
            return jsonify(result), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500


@blp.route("/entity/notifications")
class NotificationsCollection(MethodView):
    @check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.CREATE}', request)
    @blp.response(200)
    def post(self):
        try:
            form_data = request.get_json().get('formData', {})
            notification = NotificationsModel(
                subject=form_data.get('subject'),
                body=form_data.get('content'),
                created_by=form_data.get('user_id'),
                active=True,
                law_id=form_data.get('law_id'),
                profiles=", ".join(form_data.get('profiles', []))
            )
            db.session.add(notification)
            db.session.flush()

            users = form_data.get('users', [])
            recipients = [
                RecipientsModel(notification_id=notification.id, user_id=u['id'], active=True)
                for u in users
            ]
            db.session.add_all(recipients)
            db.session.commit()
            notification_response, status_code = send_auto_notification({
                'recipients': [u['email'] for u in users],
                'subject': form_data.get('subject'),
                'body': form_data.get('content')
            })
            return jsonify(notification_response), status_code
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500



@blp.route("/entity/notifications/recipients/<string:notification_id>")
class NotificationsCollection(MethodView):
    @check_permission(ResourceEnum.NOTIFICATIONS, f'{ServiceEnum.USER}-{PermissionEnum.READ_ALL}', request)
    @blp.response(200, NotificationsSchema(many=True))
    def get(self, notification_id):
        try:
            recipients = (
                db.session.query(UserModel.nombres, UserModel.email)
                .join(RecipientsModel, UserModel.id == RecipientsModel.user_id)
                .filter(RecipientsModel.notification_id == notification_id)
                .all()
            )
            result = [
                {"name": nombres, "email": email}
                for nombres, email in recipients
            ]
            return jsonify(result), 200
        except Exception as e:
            logging.error(f"Error: {e}")
            return jsonify({"error": "Internal Server Error"}), 500
