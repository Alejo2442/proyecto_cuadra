from datetime import timedelta
from models.publicacion import Publicacion, ABIERTA
from models.postulacion import Postulacion
from services.tiempo import ahora

PESO_NIVEL = 0.40
PESO_ZONA = 0.25
PESO_HORARIO = 0.15
PESO_CONFIABILIDAD = 0.20


class MotorEmparejamiento:

    @staticmethod
    def es_candidato(usuario, publicacion):
        if not usuario.disponible:
            return False, "Tu estado es No disponible. Actívalo para ver sugerencias y postularte."
        if not usuario.esta_activo():
            return False, "Tu cuenta no registra actividad en los últimos 30 días."
        if not publicacion.esta_abierta():
            return False, "La publicación ya no está abierta o no tiene cupos."
        if publicacion.autor_id == usuario.id:
            return False, "Es tu propia publicación."
        if usuario.perfil_en(publicacion.deporte_id) is None:
            return False, "No tienes un perfil de " + publicacion.deporte.nombre + ". Agrégalo en Mi perfil."
        return True, None

    @staticmethod
    def puntaje_nivel(usuario, publicacion):
        perfil = usuario.perfil_en(publicacion.deporte_id)
        if perfil is None:
            return 0
        diferencia = abs(perfil.nivel.orden - publicacion.nivel.orden)
        if diferencia == 0:
            return 100
        if diferencia == 1:
            return 50
        return 0

    @staticmethod
    def puntaje_zona(usuario, publicacion):
        return 100 if usuario.zona_id == publicacion.zona_id else 0

    @staticmethod
    def puntaje_horario(usuario, publicacion):
        return 100 if usuario.franja == publicacion.franja else 0

    @staticmethod
    def calcular_compatibilidad(usuario, publicacion):
        n = MotorEmparejamiento.puntaje_nivel(usuario, publicacion)
        z = MotorEmparejamiento.puntaje_zona(usuario, publicacion)
        h = MotorEmparejamiento.puntaje_horario(usuario, publicacion)
        c = usuario.calcular_confiabilidad()
        total = PESO_NIVEL * n + PESO_ZONA * z + PESO_HORARIO * h + PESO_CONFIABILIDAD * c
        return {
            "nivel": n,
            "zona": z,
            "horario": h,
            "confiabilidad": round(c),
            "aporte_nivel": round(PESO_NIVEL * n),
            "aporte_zona": round(PESO_ZONA * z),
            "aporte_horario": round(PESO_HORARIO * h),
            "aporte_confiabilidad": round(PESO_CONFIABILIDAD * c),
            "total": round(total),
        }

    @staticmethod
    def feed_para(usuario, deporte_id=None, zona_id=None, periodo=None):
        consulta = Publicacion.query.filter(Publicacion.estado == ABIERTA,
                                            Publicacion.fecha_hora > ahora(),
                                            Publicacion.autor_id != usuario.id)
        if deporte_id:
            consulta = consulta.filter(Publicacion.deporte_id == deporte_id)
        if zona_id:
            consulta = consulta.filter(Publicacion.zona_id == zona_id)
        if periodo == "hoy":
            fin = ahora().replace(hour=23, minute=59, second=59)
            consulta = consulta.filter(Publicacion.fecha_hora <= fin)
        elif periodo == "semana":
            consulta = consulta.filter(Publicacion.fecha_hora <= ahora() + timedelta(days=7))
        elif periodo == "mes":
            consulta = consulta.filter(Publicacion.fecha_hora <= ahora() + timedelta(days=30))

        postuladas = {p.publicacion_id: p for p in Postulacion.query.filter_by(usuario_id=usuario.id)}

        resultados = []
        for publicacion in consulta.all():
            candidato, _ = MotorEmparejamiento.es_candidato(usuario, publicacion)
            if not candidato:
                continue
            compatibilidad = MotorEmparejamiento.calcular_compatibilidad(usuario, publicacion)
            resultados.append({
                "publicacion": publicacion,
                "compatibilidad": compatibilidad,
                "postulacion": postuladas.get(publicacion.id),
            })

        resultados.sort(key=lambda r: (-r["compatibilidad"]["total"], r["publicacion"].fecha_hora))
        return resultados

    @staticmethod
    def postulantes_de(publicacion):
        filas = []
        for postulacion in publicacion.postulaciones:
            filas.append({
                "postulacion": postulacion,
                "compatibilidad": MotorEmparejamiento.calcular_compatibilidad(postulacion.usuario, publicacion),
            })
        filas.sort(key=lambda f: -f["compatibilidad"]["total"])
        return filas
