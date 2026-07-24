class NotificationError(Exception):
    pass


class NotificationServiceError(Exception):
    pass


class EncryptNotificationError(NotificationError):
    pass


class SendNotificationException(NotificationServiceError):
    pass
