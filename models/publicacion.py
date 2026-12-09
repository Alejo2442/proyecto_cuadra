from extensions import db
from services.tiempo import ahora, franja_de

ABIERTA = "Abierta"
COMPLETA = "Completa"
FINALIZADA = "Finalizada"
CANCELADA = "Cancelada"

MAX_ABIERTAS = 3


class Publicacion(db.Model):
    __tablename__ = "publicaciones"

    id = db.Column(db.Integer, primary_key=True)
    autor_id = db.Column(db.Integer, db.ForeignKey("usuarios.id"), nullable=False)
    deporte_id = db.Column(db.Integer, db.ForeignKey("deportes.id"), nullable=False)
    nivel_id = db.Column(db.Integer, db.ForeignKey("niveles.id"), nullable=False)
    zona_id = db.Column(db.Integer, db.ForeignKey("zonas.id"), nullable=False)
    titulo = db.Column(db.String(80), nullable=False)
    descripcion = db.Column(db.String(300))
    fecha_hora = db.Column(db.DateTime, nullable=False)
    cupos = db.Column(db.Integer, nullable=False)
    estado = db.Column(db.Enum(ABIERTA, COMPLETA, FINALIZADA, CANCELADA, name="estado_publicacion"),
                       nullable=False, default=ABIERTA)
    creada_en = db.Column(db.DateTime, nullable=False, default=ahora)

    autor = db.relationship("Usuario", back_populates="publicaciones")
    deporte = db.relationship("Deporte")
    nivel = db.relationship("Nivel")
    zona = db.relationship("Zona")
    postulaciones = db.relationship("Postulacion", back_populates="publicacion",
                                    cascade="all, delete-orphan", order_by="Postulacion.id")

    @property
    def franja(self):
        return franja_de(self.fecha_hora)

    def aceptadas(self):
        return [p for p in self.postulaciones if p.estado == "Aceptada"]

    def pendientes(self):
        return [p for p in self.postulaciones if p.estado == "Pendiente"]

    def cupos_libres(self):
        return self.cupos - len(self.aceptadas())

    def ya_paso(self):
        return self.fecha_hora <= ahora()

    def esta_abierta(self):
        return self.estado == ABIERTA and self.cupos_libres() > 0 and not self.ya_paso()

    def rechazar_pendientes(self):
        for postulacion in self.pendientes():
            postulacion.rechazar()

    def cerrar_si_completa(self):
        if self.estado == ABIERTA and self.cupos_libres() <= 0:
            self.estado = COMPLETA
            self.rechazar_pendientes()

    def finalizar(self):
        self.estado = FINALIZADA
        self.rechazar_pendientes()

    def cancelar(self):
        self.estado = CANCELADA
        self.rechazar_pendientes()

    def actualizar_estado(self):
        if self.estado in (ABIERTA, COMPLETA) and self.ya_paso():
            self.finalizar()
            return True
        return False

    def asistencias_pendientes(self):
        return [p for p in self.aceptadas() if p.asistio is None]

    @staticmethod
    def finalizar_vencidas():
        vencidas = Publicacion.query.filter(Publicacion.estado.in_([ABIERTA, COMPLETA]),
                                            Publicacion.fecha_hora <= ahora()).all()
        for publicacion in vencidas:
            publicacion.finalizar()
        if vencidas:
            db.session.commit()
