from django.db import connection


def read_database_status():
    """Reads real data so a passing check proves the schema is reachable."""
    with connection.cursor() as cursor:
        cursor.execute("SELECT DATABASE()")
        database_name = cursor.fetchone()[0]
        cursor.execute("SELECT COUNT(*) FROM roles")
        roles_count = cursor.fetchone()[0]
    return {"database": database_name, "roles_count": roles_count}