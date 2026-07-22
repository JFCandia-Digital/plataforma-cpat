from marshmallow import ValidationError
import pytest

from dto import UploadDocumentSchema, DocumentSchema

def test_validate_document():
    # given
    schema = DocumentSchema()
    data = {
        "user_id": 1,
        "filename": "ClissmanCVAct.pdf",
        "s3_url": "https://s3.amazonaws.com/act-cv/ClissmanCVAct.pdf"
    }

    # when
    document = schema.load(data)
    
    # then
    assert document.user_id == 1
    assert document.filename == "ClissmanCVAct.pdf"
    assert document.s3_url == "https://s3.amazonaws.com/act-cv/ClissmanCVAct.pdf"

def test_missing_fields():
    # given
    schema = UploadDocumentSchema()
    data = {
        "user_id": 1
    }
    
    # when/then
    with pytest.raises(ValidationError):
        schema.load(data)