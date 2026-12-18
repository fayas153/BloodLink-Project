from .models import AdminAuditLog


# ==================================================
# CREATE ADMINISTRATIVE AUDIT RECORD
# ==================================================

def create_admin_audit(
    actor,
    action,
    target_type,
    target_identifier,
    previous_value,
    new_value
):

    return AdminAuditLog.objects.create(

        actor=actor,

        action=action,

        target_type=target_type,

        target_identifier=str(
            target_identifier
        ),

        previous_value=previous_value,

        new_value=new_value

    )