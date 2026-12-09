from datetime import timedelta
from app import app
from extensions import db
from models.usuario import Usuario
from models.deporte import Deporte
from models.nivel import Nivel
from models.zona import Zona
from models.ciudad import Ciudad
from models.perfil_deportivo import PerfilDeportivo
from models.publicacion import Publicacion, FINALIZADA
from models.postulacion import Postulacion, ACEPTADA
from services.tiempo import ahora

CONTRASENA = "1234"


def cedula_valida(numero):
    base = "17" + str(numero).zfill(7)
    suma = 0
    for digito, coeficiente in zip(base, [2, 1, 2, 1, 2, 1, 2, 1, 2]):
        producto = int(digito) * coeficiente
        suma += producto - 9 if producto > 9 else producto
    return base + str((10 - suma % 10) % 10)


def proximo(dia_semana, hora, minimo_dias=1):
    fecha = ahora().replace(hour=hora, minute=0, second=0) + timedelta(days=minimo_dias)
    while fecha.weekday() != dia_semana:
        fecha += timedelta(days=1)
    return fecha


def crear_demo():
    if Usuario.query.filter_by(usuario="carlos_10").first():
        print("Los datos de demostración ya existen.")
        return

    futbol = Deporte.query.filter_by(nombre="Fútbol").one()
    jiujitsu = Deporte.query.filter_by(nombre="Jiu-jitsu").one()
    quito = Ciudad.query.filter_by(nombre="Quito").one()
    guayaquil = Ciudad.query.filter_by(nombre="Guayaquil").one()

    def nivel(deporte, orden):
        return Nivel.query.filter_by(deporte_id=deporte.id, orden=orden).one()

    def zona(ciudad, nombre):
        return Zona.query.filter_by(ciudad_id=ciudad.id, nombre=nombre).one()

    norte, centro = zona(quito, "Norte"), zona(quito, "Centro")
    samborondon = zona(guayaquil, "Samborondón")

    usuarios = {}
    datos = [
        ("alejo_mtz", norte, "Noche", [(futbol, 2, "Medio"), (jiujitsu, 2, None)]),
        ("carlos_10", norte, "Noche", [(futbol, 2, "Delantero")]),
        ("mateo_gk", norte, "Noche", [(futbol, 2, "Arquero")]),
        ("andres07", norte, "Tarde", [(futbol, 2, "Arquero")]),
        ("luis_p", norte, "Noche", [(futbol, 3, "Arquero")]),
        ("juanfer", norte, "Noche", [(futbol, 3, "Delantero")]),
        ("dani_r", norte, "Noche", [(futbol, 2, "Medio")]),
        ("los_cracks", norte, "Mañana", [(futbol, 3, None)]),
        ("roll_master", centro, "Noche", [(jiujitsu, 2, None)]),
        ("futbol_sam", samborondon, "Tarde", [(futbol, 2, None)]),
        ("liga_barrial", norte, "Noche", [(futbol, 2, None)]),
    ]
    for i, (nombre, su_zona, franja, perfiles) in enumerate(datos, start=1):
        usuario = Usuario(usuario=nombre, cedula=cedula_valida(i), telefono="09900000" + str(i).zfill(2),
                          zona=su_zona, franja=franja, disponible=True, ultima_actividad=ahora())
        usuario.set_contrasena(CONTRASENA)
        db.session.add(usuario)
        for deporte, orden, posicion in perfiles:
            db.session.add(PerfilDeportivo(usuario=usuario, deporte=deporte,
                                           nivel=nivel(deporte, orden), posicion=posicion))
        usuarios[nombre] = usuario

    historial = {"mateo_gk": [True] * 9 + [False], "luis_p": [True, True, False, False],
                 "juanfer": [True, True, False]}
    for semana in range(10):
        fecha = ahora().replace(hour=20, minute=0, second=0) - timedelta(weeks=semana + 2)
        pasada = Publicacion(autor=usuarios["liga_barrial"], deporte=futbol, nivel=nivel(futbol, 2), zona=norte,
                             titulo="Partido de liga · fecha " + str(10 - semana), fecha_hora=fecha,
                             cupos=3, estado=FINALIZADA, creada_en=fecha - timedelta(days=3))
        db.session.add(pasada)
        for nombre, asistencias in historial.items():
            if semana < len(asistencias):
                db.session.add(Postulacion(publicacion=pasada, usuario=usuarios[nombre], estado=ACEPTADA,
                                           asistio=asistencias[semana], creada_en=fecha - timedelta(days=2)))

    arquero = Publicacion(autor=usuarios["carlos_10"], deporte=futbol, nivel=nivel(futbol, 2), zona=norte,
                          titulo="Falta 1 arquero", fecha_hora=proximo(3, 20), cupos=1,
                          descripcion="Partido de fútbol 7 en la cancha sintética de la Av. De la Prensa.")
    db.session.add(arquero)
    mensajes = {"mateo_gk": "Juego de arquero hace 5 años, llego puntual.",
                "andres07": "Es mi primer partido en Cuadra.",
                "luis_p": "Puedo jugar también de defensa."}
    for nombre, mensaje in mensajes.items():
        db.session.add(Postulacion(publicacion=arquero, usuario=usuarios[nombre], mensaje=mensaje))

    db.session.add_all([
        Publicacion(autor=usuarios["los_cracks"], deporte=futbol, nivel=nivel(futbol, 3), zona=norte,
                    titulo="Faltan 2 para fútbol 7", fecha_hora=proximo(5, 9), cupos=2),
        Publicacion(autor=usuarios["roll_master"], deporte=jiujitsu, nivel=nivel(jiujitsu, 2), zona=centro,
                    titulo="Sparring cinturón azul", fecha_hora=proximo(1, 19), cupos=1),
        Publicacion(autor=usuarios["futbol_sam"], deporte=futbol, nivel=nivel(futbol, 2), zona=samborondon,
                    titulo="Partido amistoso 5 vs 5", fecha_hora=proximo(6, 17), cupos=3),
    ])

    ayer = ahora().replace(hour=9, minute=0, second=0) - timedelta(days=1)
    jugado = Publicacion(autor=usuarios["carlos_10"], deporte=futbol, nivel=nivel(futbol, 2), zona=norte,
                         titulo="Faltan 3 para fútbol 7", fecha_hora=ayer, cupos=3, estado=FINALIZADA,
                         creada_en=ayer - timedelta(days=3))
    db.session.add(jugado)
    for nombre in ("mateo_gk", "juanfer", "dani_r"):
        db.session.add(Postulacion(publicacion=jugado, usuario=usuarios[nombre], estado=ACEPTADA,
                                   creada_en=ayer - timedelta(days=2)))

    db.session.commit()
    print("Datos de demostración creados. Todos los usuarios tienen la contraseña " + CONTRASENA)


with app.app_context(), db.session.no_autoflush:
    crear_demo()
