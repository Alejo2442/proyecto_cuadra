from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from extensions import db
from models.publicacion import Publicacion
from models.postulacion import Postulacion, PENDIENTE
from services.motor_emparejamiento import MotorEmparejamiento
from controllers.decoradores import deportista_requerido

postulaciones_bp = Blueprint("postulaciones", __name__, url_prefix="/mis-postulaciones")


@postulaciones_bp.route("/")
@deportista_requerido
def listar():
    postulaciones = (Postulacion.query.filter_by(usuario_id=current_user.id)
                     .order_by(Postulacion.creada_en.desc()).all())
    return render_template("postulaciones/lista.html", postulaciones=postulaciones)


@postulaciones_bp.route("/postular/<int:publicacion_id>", methods=["POST"])
@deportista_requerido
def postular(publicacion_id):
    publicacion = db.get_or_404(Publicacion, publicacion_id)
    candidato, motivo = MotorEmparejamiento.es_candidato(current_user, publicacion)
    mensaje = request.form.get("mensaje", "").strip()[:200] or None

    if not candidato:
        flash(motivo, "error")
    elif Postulacion.query.filter_by(publicacion_id=publicacion.id, usuario_id=current_user.id).first():
        flash("Ya te postulaste a esta publicación", "error")
    else:
        db.session.add(Postulacion(publicacion=publicacion, usuario=current_user, mensaje=mensaje))
        db.session.commit()
        flash("Te postulaste. El autor verá tu compatibilidad y tu confiabilidad", "ok")
    return redirect(url_for("feed.detalle", id=publicacion.id))


@postulaciones_bp.route("/retirar/<int:id>", methods=["POST"])
@deportista_requerido
def retirar(id):
    postulacion = db.get_or_404(Postulacion, id)
    if postulacion.usuario_id != current_user.id:
        abort(403)
    if postulacion.estado != PENDIENTE:
        flash("Solo puedes retirar una postulación pendiente", "error")
    else:
        db.session.delete(postulacion)
        db.session.commit()
        flash("Postulación retirada", "ok")
    return redirect(url_for("postulaciones.listar"))
