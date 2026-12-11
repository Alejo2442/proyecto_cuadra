from flask import Blueprint, render_template, redirect, url_for, flash, request 
from datetime import datetime, timedelta
from extensions import db
from models.usuario import Usuario
from models.publicacion import Publicacion, FINALIZADA, CANCELADA
from controllers.decoradores import admin_requerido

moderacion_bp = Blueprint("moderacion", __name__, url_prefix="/moderacion")


@moderacion_bp.route("/publicaciones")
@admin_requerido
def publicaciones():
    fecha= request.args.get("fecha","")
    if fecha:
        fecha = datetime.strptime(fecha, "%Y-%m-%d")
        consulta = Publicacion.query.filter(Publicacion.fecha_hora >= fecha)
    else:
        consulta = Publicacion.query
    lista = consulta.order_by(Publicacion.fecha_hora.desc()).all()
    return render_template("moderacion/publicaciones.html", publicaciones=lista)


@moderacion_bp.route("/publicaciones/<int:id>/cancelar", methods=["POST"])
@admin_requerido
def cancelar(id):
    publicacion = db.get_or_404(Publicacion, id)
    if publicacion.estado in (FINALIZADA, CANCELADA):
        flash("Esa publicación ya no se puede cancelar", "error")
    else:
        publicacion.cancelar()
        db.session.commit()
        flash("Publicación cancelada por moderación", "ok")
    return redirect(url_for("moderacion.publicaciones"))


@moderacion_bp.route("/asistencia")
@admin_requerido
def asistencia():
    deportistas = Usuario.query.filter_by(es_admin=False).order_by(Usuario.usuario).all()
    return render_template("moderacion/asistencia.html", deportistas=deportistas)
