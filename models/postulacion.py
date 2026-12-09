from extensions import db
from services.tiempo import ahora

PENDIENTE = "Pendiente"
ACEPTADA = "Aceptada"
RECHAZADA = "Rechazada"


class Postulacion(db.Model):
    __tablename__ = "postulaciones"
    __table_args__ = (db.UniqueConstraint("publicacion_id", "usuario_id"),)

    id = db.Column(db.Integer, primary_key=True)
    publicacion_id = db.Column(db.Integer, db.ForeignKey("publicaciones.id"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    mensaje = db.Column(db.String(200))
    estado = db.Column(db.Enum(PENDIENTE, ACEPTADA, RECHAZADA, name="estado_postulacion"),
                       nullable=False, default=PENDIENTE)
    asistio = db.Column(db.Boolean)
    creada_en = db.Column(db.DateTime, nullable=False, default=ahora)

    publicacion = db.relationship("Publicacion", back_populates="postulaciones")
    usuario = db.relationship("Usuario", back_populates="postulaciones")

    def aceptar(self):
        self.estado = ACEPTADA
        self.publicacion.cerrar_si_completa()

    def rechazar(self):
        self.estado = RECHAZADA

    def registrar_asistencia(self, se_presento):
        self.asistio = se_presento

    def texto_asistencia(self):
        if self.asistio is None:
            return "Sin registrar"
        return "Se presentó" if self.asistio else "No se presentó"
