"""Detecta en reseñas quejas que resuelven el chatbot de WhatsApp o la secretaria de voz."""
import re
import unicodedata
from datetime import datetime, timezone


def norm(s):
    s = unicodedata.normalize("NFD", (s or "").lower())
    return re.sub(r"[ \t]+", " ", "".join(c for c in s if unicodedata.category(c) != "Mn"))


# Todo sobre texto en minúsculas y sin acentos. Castellano, valenciano/catalán e inglés.
TEL = r"(?:telefon\w*|telf\w*|tfno|tlf\w*|movil|llamad\w+|trucad\w+|phone|calls?)"
WA = r"(?:whats?\s?app?s?|wh?ats?ap\w*|wasap\w*|guasap\w*|mensajes?|missatges?|instagram|messages?)"
NO = r"(?:no|nunca|jamas|nadie|ni|tampoco|ningu|mai|never|nobody|no one|not|don'?t|didn'?t|doesn'?t|won'?t)"
RESP = (r"(?:cog\w+|contest\w+|respond\w+|respuesta|atiend\w+|atend\w+|descuelg\w+|descolg\w+|"
        r"agaf\w+|contesten|respon(?!sab)\w*|answer\w*|pick\w* up|repl(?:y|ies|ied))")
G = r"[^.!?\n]{0,%d}?"
LLAMAR = r"(?:llam\w+|truc\w+|telefone\w+|call(?:ed|ing)?|rang)"

PATRONES = {
    "telefono": [
        rf"\b{NO}\b{G % 25}\b{RESP}{G % 25}\b{TEL}\b",
        rf"\b{TEL}\b{G % 30}\b{NO}\b{G % 15}\b{RESP}",
        rf"\b{LLAMAR}\b{G % 60}\b(?:nadie|no|nunca|ni|ningu|nobody|no one|never)\b{G % 15}\b{RESP}",
        rf"\b(?:imposible|dificil|odisea|impossible)\b{G % 35}\b(?:contactar|comunicar\w*|hablar|localizar\w*|contact)\b",
        rf"\b(?:imposible|impossible)\b{G % 25}\b(?:por telefono|cojan|contesten|telefon\w*)\b",
        r"\b(?:siempre|continuamente|todo el (?:dia|rato)) (?:comunica|comunicando|apagado|ocupado)\b",
        rf"\btelefono\b{G % 20}\b(?:comunica\w*|apagado|descolgado|desconectado|suena y suena)\b",
        rf"\b{NO}\b{G % 15}\b(?:devolvi\w+|devuelv\w+|returned)\b{G % 12}\b(?:llamada|call)s?\b",
        r"\b(?:me|nos|te) (?:colgaron|colgo|han colgado|cuelgan)\b",
        r"\b(?:imposible|impossible|no hay (?:forma|manera|quien)|ni manera|no hubo (?:forma|manera))\b[^.!?\n]{0,30}?\b(?:cojan|cogieran|cogiera|coja|contesten|contestaran|localic\w+|localiz\w+|contact\w+|respondan)\b",
        rf"\b{LLAMAR}\b{G % 40}\b(?:no hay (?:forma|manera|quien)|imposible|ni manera|ni caso|en vano|sin exito)\b",
        r"\b(?:salta|sale|dej\w+|mensajes? en)\b[^.!?\n]{0,25}\b(?:contestador|buzon)\b",
        r"\b(?:no|nunca|jamas|nadie|ni)\b[^.!?\n]{0,15}\b(?:descuelg\w+|descolg\w+|cog\w+ las llamadas)\b",
        r"\bcomunica(?:n|ba|ban)? (?:siempre|todo el|continuamente|constantemente)\b",
        r"\bnadie\b[^.!?\n]{0,12}\b(?:lo|la) (?:cogio|coge|cogia|cogian)\b",
        r"\btelefono\b[^.!?\n]{0,12}\b(?:de adorno|para nada|no sirve|no funciona|no existe)\b",
        r"\b(?:que me |que nos |me |nos )(?:llamarian|iban a llamar|llamaban)\b[^.!?\n]{0,40}?\b(?:esperando|hasta hoy|nunca|nada|no)\b",
        r"\b(?:intent\w+|trat\w+)\b[^.!?\n]{0,50}?\bni (?:llamadas|por telefono)\b",
        r"\b(?:ignor\w+|pas\w+ de)\b[^.!?\n]{0,15}\b(?:llamadas|telefono)\b",
    ],
    "whatsapp": [
        rf"\b{NO}\b{G % 25}\b{RESP}{G % 25}\b{WA}\b",
        rf"\b{WA}\b{G % 45}\b(?:no|nunca|nadie|ni|jamas|ningu|sin|never|no one)\b{G % 15}\b(?:{RESP}|le\w+)",
        r"\b(?:dej\w+|deix\w+) en visto\b|\ben leido\b",
        rf"\b(?:ignor\w+|pas\w+ de|ni caso)\b{G % 20}\b{WA}\b",
        rf"\b{WA}\b{G % 30}\b(?:ignor\w+|ni caso|en vano)\b",
        rf"\b{WA}\b{G % 25}\b(?:contest\w+|respond\w+)\b{G % 12}\b(?:a los|despues de|al cabo de|tras) (?:\w+ )?(?:\d+|dos|tres|cuatro|varios|unos) (?:dias|horas|semanas)",
        rf"\b(?:intent\w+|trat\w+)\b{G % 60}\bni\b{G % 15}\b(?:mensajes|whats?app)\b",
        rf"\b(?:tard\w+|dias|horas)\b{G % 25}\b{RESP}{G % 20}\b{WA}\b",
        rf"\b{WA}\b{G % 25}\btard\w+{G % 20}\b(?:{RESP}|dias|horas)",
    ],
    "reservas": [
        rf"\b(?:no|sin)\b{G % 25}\b(?:encontr\w+|constaba|aparec\w+|figuraba|guardar\w*|apunt\w+|anot\w+|registr\w+|respet\w+|tenian)\b{G % 20}\b(?:reserva|cita|mesa|hora)\b",
        rf"\b(?:reserva|cita)\b{G % 25}\bno\b{G % 12}\b(?:constaba|aparec\w+|figuraba|estaba|exist\w+|la tenian|la encontr\w+|respet\w+)",
        r"\b(?:perdi\w+|olvid\w+|equivoc\w+|confund\w+|lio con|error (?:en|con)|se les paso)\b[^.!?\n]{0,25}?\b(?:reservas?|citas?)\b",
        r"\b(?:cancel\w+|anul\w+|cambi\w+)\b[^.!?\n]{0,30}?\b(?:reserva|cita|hora)\b[^.!?\n]{0,30}?\bsin (?:avis\w+|previo|decir)",
        r"\b(?:imposible|dificil|odisea|complicad\w+|no (?:hay manera|hay forma|se puede|pude|pudimos|consig\w+|logr\w+))\b[^.!?\n]{0,25}?\b(?:reservar|reserva|cita|coger hora|pedir hora)\b",
        r"\b(?:nos|me) (?:dicen|dijeron|dijo|dice)\b[^.!?\n]{0,15}\bno (?:hay|habia|tenia\w*|tienen|teniamos|consta\w*)\b[^.!?\n]{0,15}\b(?:reserva|cita)\b",
        r"\b(?:reserva|cita)\b[^.!?\n]{0,50}?\b(?:te|me|nos) (?:la|lo) (?:anul\w+|cancel\w+|cambi\w+)",
        r"\b(?:reserva|cita)\b[^.!?\n]{0,60}?\bno (?:les |le )?(?:constaba|figuraba|aparecia|salia)\b",
        r"\b(?:cambi\w+|cancel\w+|anul\w+)\b[^.!?\n]{0,12}\b(?:cita|reserva)\b[^.!?\n]{0,30}\b(?:sin preguntar\w*|\w+ veces|el dia antes|el mismo dia|a ultima hora)\b",
        r"\b(?:overbooking|doble reserva|double booked)\b",
        r"\b(?:lost|no record of|cancelled|canceled)\b[^.!?\n]{0,15}\b(?:reservation|booking|appointment)\b",
        r"\b(?:teniamos|tenia|con|hicimos|hice) (?:una |la )?(?:reserva|cita)\b[^.!?\n]{0,60}?\b(?:esper\w+ (?:mas de |casi |unos |\d)|no nos|sin mesa|no habia mesa)",
    ],
    "sin_respuesta": [
        rf"\b(?:nadie|nunca|jamas|siguen sin|sigo sin|ningu|nobody|never)\b{G % 12}\b(?:contest\w+|respond\w+|respuesta|respon\w*|answer\w*|repl\w+)",
        r"\bno (?:te |me |nos |les |le )?(?:contestan|contestaron|responden|respondieron|contesten|cogen|cojen)\b",
        r"\bpas\w+ de (?:contestar|responder|cogerlo|cogerte)",
    ],
}
PATRONES = {k: [re.compile(p) for p in v] for k, v in PATRONES.items()}

# Frases que se parecen a una queja y no lo son
FALSOS = [re.compile(p) for p in (
    r"\bno (?:tard\w+|dud\w+)\b[^.!?\n]{0,20}\b(?:en|a)\b",
    r"\bno (?:hace|hizo|hacia) falta\b",
    r"\bno (?:tengo|tuve|tuvimos|hubo|hay|he tenido) (?:ningun\w* )?(?:problema|queja)",
    r"\bnunca (?:tard\w+|fall\w+|dejan? de)\b",
    r"\bsin (?:ningun )?problema",
    r"\bnadie (?:\w+ )?(?:mejor|como|igual)\b|\bnadie (?:atiende|responde) (?:mejor|como)",
    r"\b(?:camarer\w+|emplead\w+|chic[oa]|dependient\w+|recepcionista)\b[^.!?\n]{0,25}\b(?:con el|mirando el|pegad\w+ al|al) (?:movil|telefono)\b",
    r"\bllam\w+ (?:al|a la|a un|a una) (?:camarer\w+|emplead\w+|dependient\w+|chic[oa])",
    r"\b(?:telefono|movil)\b[^.!?\n]{0,20}\b(?:rompi\w+|roto|arregl\w+|repar\w+)|\b(?:rompi\w+|repar\w+|arregl\w+)\b[^.!?\n]{0,15}\b(?:telefono|movil)\b",
    r"\b(?:contest\w+|respond\w+|atiend\w+)\b[^.!?\n]{0,12}\b(?:rapid\w+|enseguida|al momento|al instante)\b",
    r"\bdificil\b[^.!?\n]{0,25}\bsin reserva\b",
    r"\bconsumidor\b|\bcosumidor\b|\bhoja de reclamaciones\b",
    r"\bme (?:he )?equivo\w+",
    r"\bnadie sup\w+ (?:responder|contestar)",
    r"\bno (?:solo|solamente)\b",
    r"\b(?:never|no) (?:a )?(?:problem|issue|fail)",
)]

# Red de seguridad: reseña mala que habla del tema sin encajar en ningún patrón
TEMA = re.compile(rf"\b(?:{TEL}|whats?\s?app\w*|wasap\w*|guasap\w*|llam(?:e|o|as|ar|ando|amos)|reservas?|reservar|reservamos|"
                  r"cita|citas|contestador|instagram|appointment|reservation)\b")

ETIQUETAS = {"telefono": "No cogen el teléfono", "whatsapp": "No contestan WhatsApp/mensajes",
             "reservas": "Problemas con reservas o citas", "sin_respuesta": "Nadie responde",
             "posible": "Por revisar"}
PESO = {"telefono": 22, "whatsapp": 22, "reservas": 15, "sin_respuesta": 13, "posible": 4}


def clasificar(texto, estrellas=0):
    """Devuelve (categorías, frase que lo prueba)."""
    cats, prueba = set(), ""
    # Solo cortamos en final de frase; 'tel. 964...' no debe partir la frase.
    frases = [f.strip() for f in re.split(r"(?<=[.!?…])\s+(?=[^\d])|\n+", texto or "") if f.strip()]
    for frase in frases:
        n = norm(frase)
        if any(p.search(n) for p in FALSOS):
            continue
        en = {c for c, ps in PATRONES.items() if any(p.search(n) for p in ps)}
        if en and (not prueba or len(en) > len(cats)):
            prueba = frase
        cats |= en
    if cats & {"telefono", "whatsapp"}:
        cats.discard("sin_respuesta")
    if not cats and 0 < estrellas <= 2:
        for frase in frases:
            if TEMA.search(norm(frase)):
                cats, prueba = {"posible"}, frase
                break
    # Con 5 estrellas y una mención suelta suele ser un matiz, no una queja.
    if estrellas == 5:
        cats &= {"telefono", "whatsapp"}
    return sorted(cats), (prueba if len(prueba) <= 320 else prueba[:317] + "…") if cats else ""


def factor_fecha(fecha, hoy=None):
    if not fecha:
        return 0.5
    meses = ((hoy or datetime.now(timezone.utc)) - fecha).days / 30.4
    return 1.0 if meses <= 6 else 0.8 if meses <= 12 else 0.5 if meses <= 24 else 0.2


def analizar(n, hoy=None):
    """Añade quejas, puntuación y producto recomendado a un negocio normalizado."""
    quejas, bruto = [], 0.0
    conteo = dict.fromkeys(ETIQUETAS, 0)
    for r in n["resenas"]:
        cats, frase = clasificar(r["texto"], r["estrellas"])
        if not cats:
            continue
        for c in cats:
            conteo[c] += 1
        fe = 1.0 if 0 < r["estrellas"] <= 2 else 0.8 if r["estrellas"] in (0, 3) else 0.4
        valor = max(PESO[c] for c in cats) * fe * factor_fecha(r["fecha"], hoy)
        bruto += valor
        quejas.append({"frase": frase, "cats": cats, "estrellas": r["estrellas"],
                       "fecha": r["fecha"].strftime("%Y-%m-%d") if r["fecha"] else "", "valor": valor})
    quejas.sort(key=lambda q: -q["valor"])
    puntos = min(bruto, 75)
    claras = [q for q in quejas if q["cats"] != ["posible"]]
    if claras:
        puntos += 10 if n["telefono"] else 0
        puntos += 8 if n["num_resenas"] >= 100 else 4 if n["num_resenas"] >= 30 else 0
        puntos += 7 if not n["reserva_online"] else 0
    voz = conteo["telefono"]
    chat = conteo["whatsapp"]
    citas = conteo["reservas"] + conteo["sin_respuesta"]
    if voz and (chat or citas):
        producto = "Pack voz + WhatsApp"
    elif voz:
        producto = "Secretaria de voz IA"
    elif not claras:
        producto = "Por decidir"
    else:
        producto = "Chatbot WhatsApp"
    puntos = round(puntos)
    n.update(quejas=quejas, conteo=conteo, puntos=puntos, producto=producto,
             claras=len(claras),
             prioridad="Revisar" if not claras else "Alta" if puntos >= 60 else "Media" if puntos >= 35 else "Baja")
    n["guion"] = guion(n) if claras else ""
    return n


def guion(n):
    c = n["conteo"]
    motivos = []
    if c["telefono"]:
        motivos.append("les cuesta que les cojáis el teléfono")
    if c["whatsapp"]:
        motivos.append("no reciben respuesta a sus mensajes")
    if c["reservas"]:
        motivos.append("han tenido problemas con la reserva o la cita")
    if c["sin_respuesta"] and not motivos:
        motivos.append("no consiguen que les respondan")
    m = motivos[0] if len(motivos) == 1 else ", ".join(motivos[:-1]) + " y " + motivos[-1]
    sol = {"Secretaria de voz IA": "una secretaria de voz con IA que coge las llamadas cuando no podéis y apunta las citas",
           "Chatbot WhatsApp": "un asistente de WhatsApp que responde y gestiona reservas en vuestra agenda, también con el local cerrado",
           "Pack voz + WhatsApp": "un asistente que coge las llamadas que no podéis atender y contesta el WhatsApp, y apunta las citas en vuestra agenda"}
    return (f"Hola, soy [nombre], de Inveconnect, en Castellón. Os llamo porque en vuestras reseñas de Google "
            f"algunos clientes comentan que {m}. Es normal cuando estáis atendiendo. Tenemos {sol[n['producto']]}. "
            f"¿Os lo enseño en 15 minutos, sin compromiso?")
