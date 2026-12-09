from functools import wraps
from flask import redirect, url_for, flash
from flask_login import login_required, current_user


def admin_requerido(vista):
    @wraps(vista)
    @login_required
    def envoltura(*args, **kwargs):
        if not current_user.es_admin:
            flash("Solo el administrador puede entrar a esa sección", "error")
            return redirect(url_for("feed.para_ti"))
        return vista(*args, **kwargs)
    return envoltura


def deportista_requerido(vista):
    @wraps(vista)
    @login_required
    def envoltura(*args, **kwargs):
        if current_user.es_admin:
            flash("Esa sección es para los deportistas", "error")
            return redirect(url_for("usuarios.listar"))
        return vista(*args, **kwargs)
    return envoltura
