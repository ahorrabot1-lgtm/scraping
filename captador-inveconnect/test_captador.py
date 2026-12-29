import csv, json, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from detector import clasificar
from fuentes import cargar, fecha
from captador import celda, generar, tel_bonito

SI = [
 ("Llevo toda la mañana llamando y no cogen el teléfono", "telefono"), ("Imposible contactar con ellos", "telefono"),
 ("He llamado cinco veces y nadie contesta.", "telefono"), ("El teléfono siempre comunica", "telefono"),
 ("Nunca me devolvieron la llamada", "telefono"), ("No agafen el telèfon mai", "telefono"),
 ("They never answer the phone", "telefono"), ("Llamas y no te lo cogen", "telefono"),
 ("No contestan a los whatsapp", "whatsapp"), ("Les escribí por WhatsApp y ni responden", "whatsapp"),
 ("Me dejaron en visto", "whatsapp"), ("Mandé un wasap hace una semana y sigo sin respuesta", "whatsapp"),
 ("Tardan días en contestar los mensajes", "whatsapp"),
 ("Llegamos y no tenían nuestra reserva", "reservas"), ("Me cancelaron la cita sin avisar", "reservas"),
 ("Es imposible conseguir cita", "reservas"), ("Perdieron la reserva y nos quedamos sin cenar", "reservas"),
 ("Nuestra reserva no aparecía", "reservas"), ("Nadie responde", "sin_respuesta"),
]
NO = ["Me cogieron el teléfono enseguida y muy amables", "Contestan rápido al WhatsApp", "No tardaron en contestar al teléfono",
 "Reservamos por teléfono sin problema", "La comida no estaba buena", "No hace falta llamar por teléfono, tienen web",
 "Nunca tardan en responder los mensajes", "Teníamos reserva y todo perfecto", "Muy buena atención, volveremos",
 "No tuve ningún problema con la reserva", "Cambiaron la hora de la cita sin problema", "El camarero no nos atendió bien",
 "Llamé y me dieron cita para el mismo día", "Me perdí buscando el local pero la reserva estaba perfecta",
 "Nos atendieron sin reserva y no esperamos nada", "No puedo decir nada malo, llamé y me atendieron genial"]

SI2 = ['Intenté reservar por teléfono varias veces y fue imposible que me lo cogieran',
 'Un desastre, llamas y llamas y no hay forma de que te atiendan',
 'El sitio está bien pero para pedir cita es un suplicio, no contestan ni al teléfono ni al WhatsApp',
 'Llevo 3 días intentando pedir cita y nada, ni llamadas ni mensajes',
 'Escribí un WhatsApp y me contestaron a los 4 días',
 'Llamé para reservar y me colgaron',
 'Reservamos mesa para 6 y al llegar nos dicen que no hay reserva',
 'No hay quien les localice por teléfono',
 'Ponen un teléfono que no atiende nadie',
 'Ignoran los mensajes de WhatsApp',
 'Me dijeron que me llamarían y todavía estoy esperando',
 'Te dan cita para dentro de un mes y luego te la anulan el día antes',
 'Tienen el teléfono de adorno',
 'el tlf da tono pero no lo coge nadie',
 'He intentado contactar con ellos por teléfono y nada, siempre salta el contestador',
 'Pésima atención telefónica, no lo cogen nunca',
 'Mandamos varios mensajes por Instagram para reservar y ni caso',
 'Llamé el lunes, el martes y el miércoles. Nadie me lo cogió.',
 'Hice la reserva por la web y cuando llegamos no les constaba',
 'Me cambiaron la cita dos veces sin preguntarme',
 'Si queréis pedir cita tened paciencia porque jamás descuelgan',
 'Dejé un mensaje en el contestador y nadie me ha llamado',
 'Pone que se puede reservar por WhatsApp pero nadie lee los mensajes',
 'Comunican todo el rato, desisto',
 'Tardaron una semana en responder a mi WhatsApp',
 'Se olvidaron de nuestra reserva',
 'Tel. siempre ocupado']
NO2 = ['Se me rompió el teléfono y no me lo quisieron arreglar, nadie se responsabiliza',
 'Llamé por la mañana y no tenían hueco, pero me atendieron al día siguiente',
 'No tienen WhatsApp pero por teléfono responden siempre',
 'Fuimos sin reserva y no había mesa, normal un sábado',
 'Es difícil conseguir mesa porque está siempre lleno, reservad con tiempo',
 'El camarero estaba con el móvil y no atendía las mesas',
 'No nos cobraron la cita. Nunca he visto un trato igual',
 'Nadie atiende mejor que ellos, por teléfono o en persona',
 'Me respondieron todas las dudas por mensaje, no puedo pedir más',
 'El dentista no contestó a mis preguntas sobre el presupuesto',
 'Llamamos al camarero y no nos atendió nadie',
 'No aceptan reservas por teléfono',
 'Llamé porque no encontraba el sitio y me ayudaron',
 'No tenía cita y aun así me atendieron, un diez',
 'Los mensajes de recordatorio de la cita son muy útiles, nunca se me olvida',
 'Nos respondieron por WhatsApp en cinco minutos',
 'La comida tardó una hora y nadie se disculpó',
 'No volveré, el pelo me quedó fatal',
 'Pedí que me atendiera la misma chica y no pudo ser',
 'Contesta al teléfono una persona muy amable',
 'No me gustó que la mesa estuviera sucia',
 'Mi coche no arrancaba, llamé y vinieron enseguida',
 'El móvil no tiene cobertura dentro del local',
 'Pregunté por los alérgenos y nadie supo responder']

class T(unittest.TestCase):
    def test_quejas(self):
        for t, c in SI:
            with self.subTest(t): self.assertIn(c, clasificar(t, 1)[0])
    def test_no_quejas(self):
        for t in NO:
            with self.subTest(t): self.assertEqual(clasificar(t, 5)[0] + clasificar(t, 3)[0], [])
    def test_frases_dificiles(self):
        for t in SI2:
            with self.subTest(t): self.assertTrue(set(clasificar(t, 2)[0]) - {"posible"})
        for t in NO2:
            with self.subTest(t): self.assertEqual(clasificar(t, 3)[0], [])
    def test_reales(self):
        for t, e in (("No hay recepción, pero responden muy rápido por whatsapp", 5), ("Restaurante popular al que es difícil acceder sin reserva", 4),
                     ("Nadie me llamó y nadie me preguntó si estaba bien", 3), ("Puse una queja en la oficina del consumidor y no contestan", 3)):
            with self.subTest(t): self.assertEqual(clasificar(t, e)[0], [])
        self.assertEqual(clasificar("Llevo una semana llamando y nunca lo cogen!", 1)[0], ["telefono"])
    def test_revisar(self):
        self.assertEqual(clasificar("Fatal todo lo relacionado con mi cita", 1)[0], ["posible"])
        self.assertEqual(clasificar("Fatal todo lo relacionado con mi cita", 4)[0], [])
    def test_fechas(self):
        h = datetime(2026, 12, 28, tzinfo=timezone.utc)
        self.assertEqual(fecha("Hace 3 meses", h).month, 9); self.assertEqual(fecha("a year ago", h).year, 2025)
        self.assertEqual(fecha("2026-3-5").day, 5); self.assertIsNone(fecha(""))
    def test_utiles(self):
        self.assertEqual(tel_bonito("+34 964 12 34 56"), "964 12 34 56"); self.assertEqual(celda("=1+1"), "'=1+1")
    def test_completo(self):
        g = {"title": "Bar </script><b>X", "place_id": "a", "phone": "964123456", "review_count": 200, "web_site": "javascript:alert(1)",
             "user_reviews": [{"Name": "Persona Privada", "Rating": 1, "Description": "No cogen el teléfono", "When": "Hace 2 meses"}],
             "user_reviews_extended": [{"Name": "Persona Privada", "Rating": 0, "Description": "No cogen el teléfono", "When": ""}]}
        a = {"title": "Peluquería Y", "placeId": "b", "categoryName": "Peluquería", "reviewsCount": 5,
             "reviews": [{"text": "No contestan al whatsapp", "stars": 2, "publishedAtDate": "2026-11-01T10:00:00.000Z"}]}
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "g.json").write_text(json.dumps(g) + "\n" + json.dumps(g) + "\n" + json.dumps({**g, "place_id": "c", "status": "Cerrado permanentemente"}) + '\n{"cort')
            (d / "a.json").write_text(json.dumps([a]))
            ns = cargar([d / "g.json", d / "a.json"])
            self.assertEqual(len(ns), 2); self.assertEqual([r["estrellas"] for r in ns[0]["resenas"]], [1])
            generar([d / "g.json", d / "a.json"], d / "o")
            h = (d / "o/informe.html").read_text(); self.assertNotIn("Persona Privada", h); self.assertNotIn("Bar </script>", h)
            filas = list(csv.DictReader(open(d / "o/leads.csv", encoding="utf-8-sig"), delimiter=";"))
            self.assertEqual([f["Producto"] for f in filas], ["Secretaria de voz IA", "Chatbot WhatsApp"])

if __name__ == "__main__": unittest.main()
