from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import current_user
from extensions import db
from models.deporte import Deporte
from models.nivel import Nivel
from models.ciudad import Ciudad
from models.zona import Zona
from models.publicacion import Publicacion, ABIERTA, FINALIZADA
from models.postulacion import Postulacion, PENDIENTE
from services.validaciones import validar_publicacion
from services.motor_emparejamiento import MotorEmparejamiento
from controllers.decoradores import deportista_requerido

publicaciones_bp = Blueprint("publicaciones", __name__, url_prefix="/mis-publicaciones")


def publicacion_propia(id):
    publicacion = db.get_or_404(Publicacion, id)
    if publicacion.autor_id != current_user.id:
        abort(403)
    return publicacion


def mostrar_formulario(publicacion, datos):
    deporte_id = datos.get("deporte_id")
    ciudad_id = datos.get("ciudad_id")
    niveles = Nivel.query.filter_by(deporte_id=int(deporte_id)).order_by(Nivel.orden).all() if deporte_id else []
    zonas = Zona.query.filter_by(ciudad_id=int(ciudad_id)).order_by(Zona.nombre).all() if ciudad_id else []
    return render_template("publicaciones/formulario.html", publicacion=publicacion, datos=datos,
                           deportes=Deporte.query.order_by(Deporte.nombre).all(), niveles=niveles,
                           ciudades=Ciudad.query.order_by(Ciudad.nombre).all(), zonas=zonas)


@publicaciones_bp.route("/")
@deportista_requerido
def listar():
    publicaciones = (Publicacion.query.filter_by(autor_id=current_user.id)
                     .order_by(Publicacion.fecha_hora.desc()).all())
    return render_template("publicaciones/lista.html", publicaciones=publicaciones)


@publicaciones_bp.route("/crear", methods=["GET", "POST"])
@deportista_requerido
def crear():
    if request.method == "POST":
        errores, d = validar_publicacion(request.form, current_user)
        if errores:
            for e in errores:
                flash(e, "error")
            return mostrar_formulario(None, request.form)

        db.session.add(Publicacion(autor=current_user, titulo=d["titulo"], descripcion=d["descripcion"],
                                   deporte=d["deporte"], nivel=d["nivel"], zona=d["zona"],
                                   fecha_hora=d["fecha_hora"], cupos=d["cupos"]))
        db.session.commit()
        flash("Publicación creada. Ya aparece en el feed de los deportistas compatibles", "ok")
        return redirect(url_for("publicaciones.listar"))

    datos = {}
    if current_user.zona:
        datos = {"ciudad_id": current_user.zona.ciudad_id, "zona_id": current_user.zona_id}
    return mostrar_formulario(None, datos)


@publicaciones_bp.route("/editar/<int:id>", methods=["GET", "POST"])
@deportista_requerido
def editar(id):
    publicacion = publicacion_propia(id)
    if publicacion.estado != ABIERTA:
        flash("Solo se pueden modificar publicaciones abiertas", "error")
        return redirect(url_for("publicaciones.listar"))

    if request.method == "POST":
        errores, d = validar_publicacion(request.form, current_user, publicacion)
        if errores:
            for e in errores:
                flash(e, "error")
            return mostrar_formulario(publicacion, request.form)

        publicacion.titulo, publicacion.descripcion = d["titulo"], d["descripcion"]
        publicacion.deporte, publicacion.nivel, publicacion.zona = d["deporte"], d["nivel"], d["zona"]
        publicacion.fecha_hora, publicacion.cupos = d["fecha_hora"], d["cupos"]
        publicacion.cerrar_si_completa()
        db.session.commit()
        flash("Publicación actualizada", "ok")
        return redirect(url_for("publicaciones.listar"))

    datos = {"titulo": publicacion.titulo, "descripcion": publicacion.descripcion or "",
             "deporte_id": publicacion.deporte_id, "nivel_id": publicacion.nivel_id,
             "ciudad_id": publicacion.zona.ciudad_id, "zona_id": publicacion.zona_id,
             "fecha_hora": publicacion.fecha_hora.strftime("%Y-%m-%dT%H:%M"), "cupos": publicacion.cupos}
    return mostrar_formulario(publicacion, datos)


@publicaciones_bp.route("/cancelar/<int:id>", methods=["POST"])
@deportista_requerido
def cancelar(id):
    publicacion = publicacion_propia(id)
    if publicacion.estado in (FINALIZADA, "Cancelada"):
        flash("Esa publicación ya no se puede cancelar", "error")
    else:
        publicacion.cancelar()
        db.session.commit()
        flash("Publicación cancelada", "ok")
    return redirect(url_for("publicaciones.listar"))


@publicaciones_bp.route("/<int:id>/postulantes")
@deportista_requerido
def gestionar(id):
    publicacion = publicacion_propia(id)
    filas = MotorEmparejamiento.postulantes_de(publicacion)
    return render_template("publicaciones/postulantes.html", publicacion=publicacion, filas=filas)


@publicaciones_bp.route("/postulacion/<int:id>/<accion>", methods=["POST"])
@deportista_requerido
def decidir(id, accion):
    postulacion = db.get_or_404(Postulacion, id)
    publicacion = postulacion.publicacion
    if publicacion.autor_id != current_user.id:
        abort(403)

    if postulacion.estado != PENDIENTE:
        flash("Esa postulación ya fue respondida", "error")
    elif accion == "aceptar":
        if not publicacion.esta_abierta():
            flash("La publicación ya no tiene cupos o ya no está abierta", "error")
        else:
            postulacion.aceptar()
            db.session.commit()
            flash(postulacion.usuario.usuario + " fue aceptado. Ya pueden ver el WhatsApp del otro", "ok")
            if publicacion.estado != ABIERTA:
                flash("Se llenaron los cupos: la publicación pasó a Completa y se rechazaron las postulaciones pendientes", "ok")
    elif accion == "rechazar":
        postulacion.rechazar()
        db.session.commit()
        flash("Postulación de " + postulacion.usuario.usuario + " rechazada", "ok")
    else:
        abort(404)
    return redirect(url_for("publicaciones.gestionar", id=publicacion.id))


@publicaciones_bp.route("/<int:id>/asistencia", methods=["GET", "POST"])
@deportista_requerido
def asistencia(id):
    publicacion = publicacion_propia(id)
    if publicacion.estado != FINALIZADA:
        flash("La asistencia se registra cuando ya pasó la fecha y hora de la actividad", "error")
        return redirect(url_for("publicaciones.gestionar", id=id))

    if request.method == "POST":
        registrados = 0
        for postulacion in publicacion.aceptadas():
            valor = request.form.get("asistio_" + str(postulacion.id))
            if valor in ("si", "no"):
                postulacion.registrar_asistencia(valor == "si")
                registrados += 1
        db.session.commit()
        faltan = len(publicacion.asistencias_pendientes())
        if faltan:
            flash("Asistencia guardada. Falta registrar " + str(faltan) + " jugador(es)", "ok")
        else:
            flash("Asistencia guardada. La confiabilidad de cada jugador ya se actualizó", "ok")
        return redirect(url_for("publicaciones.asistencia", id=id))

    return render_template("publicaciones/asistencia.html", publicacion=publicacion)
