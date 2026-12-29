"""Lee resultados del extractor (gosom) o de Apify y los pasa a un formato común.
No se guarda el nombre, la foto ni el perfil de quien escribió la reseña."""
import json
import re
from datetime import datetime, timedelta, timezone

# Sanidad pública: contrata por licitación, no es cliente para una llamada comercial
PUBLICO = re.compile(r"centr[eo] de sal[uú][dt]\b(?! y)|hospital (?:general|provincial|universitari)|centr[eo] d.especialid|"
                     r"centro de especialidades|consultori[o]? auxiliar|ambulatori", re.I)

UNIDADES = {"minut": 0, "hour": 0, "hora": 0, "day": 1, "dia": 1, "día": 1, "week": 7, "semana": 7,
            "month": 30.4, "mes": 30.4, "year": 365, "año": 365, "ano": 365}


def fecha(valor, hoy=None):
    if not valor:
        return None
    if isinstance(valor, (int, float)):
        return datetime.fromtimestamp(valor / 1e6, timezone.utc)
    s = str(valor).strip().lower()
    if re.match(r"\d{4}-\d\d-\d\d", s):
        d = datetime.fromisoformat(s[:10])
        return d.replace(tzinfo=timezone.utc) if d.year >= 2005 else None
    m = re.match(r"\d{4}-\d{1,2}-\d{1,2}$", s)
    if m:
        a, b, c = map(int, s.split("-"))
        return datetime(a, b, c, tzinfo=timezone.utc) if a >= 2005 else None
    for u, dias in UNIDADES.items():
        if u in s:
            num = re.search(r"\d+", s)
            return (hoy or datetime.now(timezone.utc)) - timedelta(days=dias * int(num.group() if num else 1))
    return None


def leer(ruta):
    with open(ruta, encoding="utf-8-sig") as f:
        t = f.read().strip()
    if not t:
        return []
    try:
        d = json.loads(t)
        return d if isinstance(d, list) else [d]
    except json.JSONDecodeError:
        filas = []
        for linea in t.splitlines():      # una línea por negocio; la última puede estar cortada
            try:
                filas.append(json.loads(linea.strip().rstrip(",")))
            except json.JSONDecodeError:
                continue
        if not filas:
            raise ValueError(f"{ruta} no es un JSON válido")
        return filas


def _gosom(e):
    rs, vistos = [], set()
    # La misma reseña puede venir dos veces, una de ellas sin estrellas ni fecha: gana la completa.
    todas = (e.get("user_reviews_extended") or []) + (e.get("user_reviews") or [])
    for r in sorted(todas, key=lambda r: not r.get("Rating")):
        texto = r.get("text_original") or r.get("Description") or ""
        inicio = re.sub(r"\W+", "", texto.lower())[:60]
        clave = r.get("review_id") or inicio
        if not inicio or clave in vistos or inicio in vistos:
            continue
        vistos |= {clave, inicio}
        rs.append({"texto": texto, "estrellas": int(r.get("Rating") or 0),
                   "fecha": fecha(r.get("posted_at_unix_micros") or r.get("published_at") or r.get("When"))})
    dir_ = e.get("complete_address") or {}
    return {"id": e.get("place_id") or e.get("cid") or e.get("link") or "", "nombre": e.get("title") or "",
            "sector": e.get("category") or "", "ciudad": dir_.get("city") or "", "direccion": e.get("address") or "",
            "telefono": e.get("phone") or "", "web": e.get("web_site") or "", "maps": e.get("link") or "",
            "nota": e.get("review_rating") or 0, "num_resenas": e.get("review_count") or 0,
            "reserva_online": bool(e.get("reservations")),
            "cerrado": bool(re.search(r"permanent|definitiv", (e.get("status") or "").lower())), "resenas": rs}


def _apify(e):
    rs = [{"texto": r.get("text") or "", "estrellas": int(r.get("stars") or 0), "fecha": fecha(r.get("publishedAtDate"))}
          for r in e.get("reviews") or [] if r.get("text")]
    return {"id": e.get("placeId") or e.get("url") or "", "nombre": e.get("title") or "",
            "sector": e.get("categoryName") or "", "ciudad": e.get("city") or "", "direccion": e.get("address") or "",
            "telefono": e.get("phone") or "", "web": e.get("website") or "", "maps": e.get("url") or "",
            "nota": e.get("totalScore") or 0, "num_resenas": e.get("reviewsCount") or 0,
            "reserva_online": bool(e.get("reserveTableUrl") or e.get("tableReservationLinks") or e.get("bookingLinks")),
            "cerrado": bool(e.get("permanentlyClosed")), "resenas": rs}


def cargar(rutas):
    """Une ficheros, quita cerrados y duplicados (gana la ficha con más reseñas)."""
    unicos = {}
    for ruta in rutas:
        for e in leer(ruta):
            if not isinstance(e, dict):
                continue
            n = _apify(e) if "placeId" in e or "categoryName" in e else _gosom(e)
            if not n["nombre"] or n["cerrado"] or PUBLICO.search(n["nombre"]):
                continue
            k = n["id"] or (n["nombre"], n["direccion"])
            if k not in unicos or len(n["resenas"]) > len(unicos[k]["resenas"]):
                unicos[k] = n
    return list(unicos.values())
