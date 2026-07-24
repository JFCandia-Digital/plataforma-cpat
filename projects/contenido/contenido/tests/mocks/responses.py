import json
import os
import responses

from app.notifications.services import DGDEmailNotificationService


def mock_dgd_notification_service_call(request_body, success=True) -> None:
    """
    Mocks the DGD email notification service call. The notification service
    will be mocked using the responses library. The responses library will
    intercept the request and return a fake response.

    :param request_body: expected body of the API response.
    :param success: whether the response should be successful or not.
    """
    request_headers = {
        'User-Agent': 'Mozilla/5.0',
        'X-API-KEY': DGDEmailNotificationService.email_api_key
    }
    responses.post(
        url=os.getenv('EMAIL_API_URL'),
        body='{}' if success else '{"error": "Error"}',
        status=200 if success else 500,
        match=(
            responses.matchers.header_matcher(request_headers),
            responses.matchers.json_params_matcher(request_body)
        )
    )
