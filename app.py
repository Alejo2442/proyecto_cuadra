import os
from flask import Flask
from flask_login import current_user
from sqlalchemy import inspect, text
from config import Config
from extensions import db, login_manager
from models.usuario import Usuario
from models.deporte import Deporte
from models.nivel import Nivel
from models.ciudad import Ciudad
from models.zona import Zona
from models.publicacion import Publicacion
from services.tiempo import formatear_fecha
from controllers.auth_controller import auth_bp
from controllers.usuario_controller import usuarios_bp
from controllers.perfil_controller import perfiles_bp
from controllers.deporte_controller import deportes_bp
from controllers.nivel_controller import niveles_bp
from controllers.ciudad_controller import ciudades_bp
from controllers.zona_controller import zonas_bp
from controllers.api_controller import api_bp
from controllers.feed_controller import feed_bp
from controllers.publicacion_controller import publicaciones_bp
from controllers.postulacion_controller import postulaciones_bp
from controllers.cuenta_controller import cuenta_bp
from controllers.moderacion_controller import moderacion_bp


@login_manager.user_loader
def cargar_usuario(user_id):
    return db.session.get(Usuario, int(user_id))


def actualizar_esquema():
    columnas = {c["name"] for c in inspect(db.engine).get_columns("usuarios")}
    nuevas = {
        "disponible": "BOOLEAN NOT NULL DEFAULT TRUE",
        "franja": "VARCHAR(10)",
        "ultima_actividad": "TIMESTAMP",
    }
    with db.engine.begin() as conexion:
        for nombre, tipo in nuevas.items():
            if nombre not in columnas:
                conexion.execute(text("ALTER TABLE usuarios ADD COLUMN " + nombre + " " + tipo))


def cargar_datos_iniciales():
    if not Usuario.query.filter_by(usuario="admin").first():
        admin = Usuario(usuario="admin", es_admin=True)
        admin.set_contrasena(os.getenv("ADMIN_PASSWORD", "admin123"))
        db.session.add(admin)

    if not Deporte.query.first():
        niveles = {
            "Fútbol": ["Principiante", "Intermedio", "Avanzado"],
            "Jiu-jitsu": ["Cinturón blanco", "Cinturón azul", "Cinturón morado",
                          "Cinturón marrón", "Cinturón negro"],
        }
        for nombre, lista in niveles.items():
            deporte = Deporte(nombre=nombre)
            db.session.add(deporte)
            for orden, nivel in enumerate(lista, start=1):
                db.session.add(Nivel(deporte=deporte, nombre=nivel, orden=orden))

    if not Ciudad.query.first():
        zonas = {
            "Quito": ["Norte", "Centro", "Sur", "Cumbayá - Tumbaco", "Valle de los Chillos"],
            "Guayaquil": ["Norte", "Centro", "Sur", "Samborondón"],
        }
        for nombre, lista in zonas.items():
            ciudad = Ciudad(nombre=nombre)
            db.session.add(ciudad)
            for zona in lista:
                db.session.add(Zona(ciudad=ciudad, nombre=zona))

    db.session.commit()


def crear_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = "auth.login"
    login_manager.login_message = "Inicia sesión para acceder a esta página"
    login_manager.login_message_category = "error"
    app.jinja_env.filters["fecha"] = formatear_fecha

    for blueprint in (auth_bp, usuarios_bp, perfiles_bp, deportes_bp, niveles_bp, ciudades_bp,
                      zonas_bp, api_bp, feed_bp, publicaciones_bp, postulaciones_bp, cuenta_bp,
                      moderacion_bp):
        app.register_blueprint(blueprint)

    @app.before_request
    def finalizar_publicaciones_vencidas():
        if current_user.is_authenticated:
            Publicacion.finalizar_vencidas()

    with app.app_context():
        db.create_all()
        actualizar_esquema()
        cargar_datos_iniciales()

    return app


app = crear_app()

if __name__ == "__main__":
    app.run(debug=True)
