from .permisos import es_admin, es_cliente, es_conductor, es_gerencia


def roles_y_tema(request):
    user = getattr(request, "user", None)
    tema = request.session.get("tema", "oscuro") if hasattr(request, "session") else "oscuro"
    if tema not in ("oscuro", "claro"):
        tema = "oscuro"
    return {
        "es_admin": es_admin(user),
        "es_gerencia": es_gerencia(user),
        "es_conductor": es_conductor(user),
        "es_cliente": es_cliente(user),
        "tema_actual": tema,
    }