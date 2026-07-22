from sqlalchemy_softdelete.mixin import generate_soft_delete_mixin_class


def soft_delete_model(db):
    class SoftDeleteMixin(generate_soft_delete_mixin_class()):
        deleted_at: db.DateTime
    
    return SoftDeleteMixin
