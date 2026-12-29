from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.owner_context import current_owner_id


def test_current_owner_id_reads_only_server_session_context():
    owner_id = uuid4()
    db = Session()
    try:
        assert current_owner_id(db) is None
        db.info["current_owner_id"] = owner_id
        assert current_owner_id(db) == owner_id
        db.info["current_owner_id"] = "not-a-uuid"
        assert current_owner_id(db) is None
    finally:
        db.close()
