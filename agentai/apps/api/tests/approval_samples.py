from app.materials.approval_integrity import review_hash
from app.materials.schemas import MaterialRead


def confirmation(material):
    return {"confirmed": True, "expected_hash": review_hash(MaterialRead.model_validate(material))}
