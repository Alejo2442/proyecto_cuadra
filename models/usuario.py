from datetime import timedelta
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db
from services.tiempo import ahora

DIAS_ACTIVO = 30


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    usuario = db.Column(db.String(50), unique=True, nullable=False)
    contrasena_hash = db.Column(db.String(255), nullable=False)
    cedula = db.Column(db.String(10), unique=True)
    telefono = db.Column(db.String(10))
    zona_id = db.Column(db.Integer, db.ForeignKey("zonas.id"))
    es_admin = db.Column(db.Boolean, nullable=False, default=False)
    disponible = db.Column(db.Boolean, nullable=False, default=True)
    franja = db.Column(db.String(10))
    ultima_actividad = db.Column(db.DateTime)

    zona = db.relationship("Zona")
    perfiles = db.relationship("PerfilDeportivo", back_populates="usuario", cascade="all, delete-orphan")
    publicaciones = db.relationship("Publicacion", back_populates="autor", cascade="all, delete-orphan")
    postulaciones = db.relationship("Postulacion", back_populates="usuario", cascade="all, delete-orphan")

    def set_contrasena(self, contrasena):
        self.contrasena_hash = generate_password_hash(contrasena)

    def verificar_contrasena(self, contrasena):
        return check_password_hash(self.contrasena_hash, contrasena)

    def registrar_actividad(self):
        self.ultima_actividad = ahora()

    def esta_activo(self):
        if self.ultima_actividad is None:
            return False
        return self.ultima_actividad >= ahora() - timedelta(days=DIAS_ACTIVO)

    def perfil_en(self, deporte_id):
        for perfil in self.perfiles:
            if perfil.deporte_id == deporte_id:
                return perfil
        return None

    def historial_asistencia(self):
        registradas = [p for p in self.postulaciones if p.estado == "Aceptada" and p.asistio is not None]
        presentes = [p for p in registradas if p.asistio]
        return len(presentes), len(registradas)

    def calcular_confiabilidad(self):
        presentes, registradas = self.historial_asistencia()
        if registradas == 0:
            return 100.0
        return presentes / registradas * 100

    def es_nuevo(self):
        return self.historial_asistencia()[1] == 0

    def enlace_whatsapp(self):
        if not self.telefono:
            return None
        return "https://wa.me/593" + self.telefono[1:]
