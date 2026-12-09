from flask import Blueprint, render_template, request, redirect, url_for
from flask_login import current_user
from extensions import db
from models.deporte import Deporte
from models.zona import Zona
from models.ciudad import Ciudad
from models.publicacion import Publicacion
from models.postulacion import Postulacion
from services.motor_emparejamiento import MotorEmparejamiento
from controllers.decoradores import deportista_requerido

feed_bp = Blueprint("feed", __name__)

PERIODOS = [("", "Todas las fechas"), ("hoy", "Hoy"), ("semana", "Esta semana"), ("mes", "Este mes")]


@feed_bp.route("/para-ti")
@deportista_requerido
def para_ti():
    deporte_id = request.args.get("deporte_id", type=int)
    zona_id = request.args.get("zona_id", type=int)
    periodo = request.args.get("periodo", "")

    resultados = []
    if current_user.disponible:
        resultados = MotorEmparejamiento.feed_para(current_user, deporte_id, zona_id, periodo)

    zonas = Zona.query.join(Ciudad).order_by(Ciudad.nombre, Zona.nombre).all()
    return render_template("feed/para_ti.html", resultados=resultados,
                           deportes=Deporte.query.order_by(Deporte.nombre).all(), zonas=zonas,
                           periodos=PERIODOS,
                           filtros={"deporte_id": deporte_id, "zona_id": zona_id, "periodo": periodo})


@feed_bp.route("/publicacion/<int:id>")
@deportista_requerido
def detalle(id):
    publicacion = db.get_or_404(Publicacion, id)
    if publicacion.autor_id == current_user.id:
        return redirect(url_for("publicaciones.gestionar", id=id))

    candidato, motivo = MotorEmparejamiento.es_candidato(current_user, publicacion)
    compatibilidad = None
    if current_user.perfil_en(publicacion.deporte_id):
        compatibilidad = MotorEmparejamiento.calcular_compatibilidad(current_user, publicacion)
    postulacion = Postulacion.query.filter_by(publicacion_id=id, usuario_id=current_user.id).first()

    return render_template("feed/detalle.html", publicacion=publicacion, compatibilidad=compatibilidad,
                           candidato=candidato, motivo=motivo, postulacion=postulacion)
