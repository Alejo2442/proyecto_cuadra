from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from extensions import db
from models.ciudad import Ciudad
from models.zona import Zona
from models.deporte import Deporte
from models.nivel import Nivel
from models.perfil_deportivo import PerfilDeportivo
from services.validaciones import validar_contacto
from services.tiempo import FRANJAS
from controllers.perfil_controller import validar_perfil
from controllers.decoradores import deportista_requerido

cuenta_bp = Blueprint("cuenta", __name__, url_prefix="/mi-perfil")


def mostrar_perfil(datos, datos_deporte, perfil_editado=None):
    ciudad_id = datos.get("ciudad_id")
    zonas = Zona.query.filter_by(ciudad_id=int(ciudad_id)).order_by(Zona.nombre).all() if ciudad_id else []
    deporte_id = datos_deporte.get("deporte_id")
    niveles = Nivel.query.filter_by(deporte_id=int(deporte_id)).order_by(Nivel.orden).all() if deporte_id else []
    presentes, registradas = current_user.historial_asistencia()
    return render_template("cuenta/mi_perfil.html", datos=datos, datos_deporte=datos_deporte,
                           ciudades=Ciudad.query.order_by(Ciudad.nombre).all(), zonas=zonas,
                           deportes=Deporte.query.order_by(Deporte.nombre).all(), niveles=niveles,
                           franjas=FRANJAS, perfil_editado=perfil_editado,
                           presentes=presentes, registradas=registradas)


def datos_actuales():
    return {"telefono": current_user.telefono or "", "franja": current_user.franja or "",
            "ciudad_id": current_user.zona.ciudad_id if current_user.zona else "",
            "zona_id": current_user.zona_id or ""}


@cuenta_bp.route("/", methods=["GET", "POST"])
@deportista_requerido
def ver():
    if request.method == "POST":
        errores, d = validar_contacto(request.form)
        if errores:
            for e in errores:
                flash(e, "error")
            return mostrar_perfil(request.form, {})
        current_user.telefono, current_user.zona, current_user.franja = d["telefono"], d["zona"], d["franja"]
        db.session.commit()
        flash("Datos actualizados", "ok")
        return redirect(url_for("cuenta.ver"))
    return mostrar_perfil(datos_actuales(), {})


@cuenta_bp.route("/disponibilidad", methods=["POST"])
@deportista_requerido
def cambiar_disponibilidad():
    current_user.disponible = not current_user.disponible
    db.session.commit()
    if current_user.disponible:
        flash("Ahora estás disponible: verás sugerencias y podrás postularte", "ok")
    else:
        flash("Ahora estás no disponible: no recibirás sugerencias ni podrás postularte", "ok")
    return redirect(request.referrer or url_for("feed.para_ti"))


@cuenta_bp.route("/deportes", methods=["POST"])
@cuenta_bp.route("/deportes/<int:id>", methods=["POST"])
@deportista_requerido
def guardar_deporte(id=None):
    perfil = None
    if id is not None:
        perfil = db.get_or_404(PerfilDeportivo, id)
        if perfil.usuario_id != current_user.id:
            abort(403)

    form = request.form.copy()
    form["usuario_id"] = str(current_user.id)
    errores, d = validar_perfil(form, perfil)
    if errores:
        for e in errores:
            flash(e, "error")
        return mostrar_perfil(datos_actuales(), request.form, perfil)

    if perfil is None:
        db.session.add(PerfilDeportivo(usuario=current_user, deporte=d["deporte"], nivel=d["nivel"],
                                       posicion=d["posicion"], peso=d["peso"]))
        flash("Deporte agregado a tu perfil", "ok")
    else:
        perfil.deporte, perfil.nivel, perfil.posicion, perfil.peso = d["deporte"], d["nivel"], d["posicion"], d["peso"]
        flash("Deporte actualizado", "ok")
    db.session.commit()
    return redirect(url_for("cuenta.ver"))


@cuenta_bp.route("/deportes/<int:id>/editar")
@deportista_requerido
def editar_deporte(id):
    perfil = db.get_or_404(PerfilDeportivo, id)
    if perfil.usuario_id != current_user.id:
        abort(403)
    datos_deporte = {"deporte_id": perfil.deporte_id, "nivel_id": perfil.nivel_id,
                     "posicion": perfil.posicion or "", "peso": perfil.peso or ""}
    return mostrar_perfil(datos_actuales(), datos_deporte, perfil)


@cuenta_bp.route("/deportes/<int:id>/eliminar", methods=["POST"])
@deportista_requerido
def eliminar_deporte(id):
    perfil = db.get_or_404(PerfilDeportivo, id)
    if perfil.usuario_id != current_user.id:
        abort(403)
    db.session.delete(perfil)
    db.session.commit()
    flash("Deporte eliminado de tu perfil", "ok")
    return redirect(url_for("cuenta.ver"))
