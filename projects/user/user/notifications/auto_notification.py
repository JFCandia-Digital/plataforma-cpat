import os
import logging
from config.db import db
from models import AutoNotificationModel
from notifications.model import Notification
from notifications.email_template import add_email_signature
from notifications.encryptors import Base64NotificationEncryptor
from notifications.notification_service import DGDEmailNotificationService


def send_auto_notification(new_notification):
    try:
        environment = os.getenv('NEW_RELIC_APP_NAME','devel')
        if "notification_id" in new_notification:
            notifications = AutoNotificationModel.query.filter_by(label=new_notification["notification_id"], active=True).all()
            if not notifications:
                return {'message': 'Notification not found in the database.'}, 200
            notification = notifications[0]
            notification_subject = notification.subject
            html_body = add_email_signature(notification.body)
            body_params = new_notification.get('bodyParameters', {})

            if 'devel' in environment:
                body_params['url'] = 'https://seguimiento.devel.digital.gob.cl/'
            elif 'cert' in environment:
                body_params['url'] = 'https://cms.seguimiento.cert.digital.gob.cl/'
            elif 'prod' in environment:
                body_params['url'] = 'https://std.digital.gob.cl/'

            body_content = html_body.format(**body_params)
        else:
            notification_subject = new_notification['subject']
            body_content = add_email_signature(new_notification['body'])

        recipients = new_notification['recipients']
        if 'devel' in environment:
            notification_subject += ' - DEVEL'
        if 'cert' in environment:
            notification_subject += ' - CERT'

        notification_to_send = Notification(
            subject=str(notification_subject),
            body=str(body_content),
        )
        notification_service = DGDEmailNotificationService(notification_encryptor=Base64NotificationEncryptor())
        notification_service.send_notification(
            recipients=recipients,
            notification=notification_to_send,
            attachment=new_notification["otf"] if "otf" in new_notification else None,
        )
        return {'message': 'The notification was sent successfully!'}, 200
    except Exception as e:
        logging.info(f"An error occurred while sending notification: {str(e)}")
        return {'message': 'An error occurred while sending notification.'}, 500


