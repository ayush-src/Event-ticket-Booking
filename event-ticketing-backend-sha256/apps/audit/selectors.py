from apps.audit.models import AuditLog


def audit_logs():
    return AuditLog.objects.all()
