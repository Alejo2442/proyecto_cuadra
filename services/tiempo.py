from datetime import datetime, timedelta, timezone

ZONA_ECUADOR = timezone(timedelta(hours=-5))

FRANJAS = ["Mañana", "Tarde", "Noche"]


def ahora():
    return datetime.now(ZONA_ECUADOR).replace(tzinfo=None, microsecond=0)


def franja_de(fecha_hora):
    if fecha_hora.hour < 12:
        return "Mañana"
    if fecha_hora.hour < 18:
        return "Tarde"
    return "Noche"


DIAS = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
MESES = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]


def formatear_fecha(fecha_hora):
    if fecha_hora is None:
        return ""
    return "{} {} {} · {}".format(DIAS[fecha_hora.weekday()], fecha_hora.day,
                                  MESES[fecha_hora.month - 1], fecha_hora.strftime("%H:%M"))
