

def test_upload_document_no_document(app_with_db):
    # when
    response = app_with_db.post('/document', json={
        "user_id": 1
    })

    # then
    assert response.status_code == 422