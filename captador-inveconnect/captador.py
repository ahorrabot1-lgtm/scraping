#!/usr/bin/env python3
"""Captador de Inveconnect: negocios cuyos clientes se quejan de que no les atienden.

  python3 captador.py buscar --zona "Castellón de la Plana" --sectores "restaurante,clínica dental"
  python3 captador.py analizar datos/*.json
"""
import argparse
import csv
import glob
import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from detector import ETIQUETAS, analizar
from fuentes import cargar

AQUI = Path(__file__).resolve().parent
DATOS = AQUI / "datos"
IMAGEN = "gosom/google-maps-scraper"
SECTORES = ["restaurante", "peluquería", "centro de estética", "clínica dental", "fisioterapeuta",
            "clínica veterinaria", "taller mecánico", "clínica médica", "barbería", "hotel"]


def buscar(a):
    DATOS.mkdir(exist_ok=True)
    zonas = [z.strip() for z in a.zona.split(",") if z.strip()]
    sectores = [s.strip() for s in a.sectores.split(",") if s.strip()] if a.sectores else SECTORES
    marca = datetime.now().strftime("%Y%m%d-%H%M%S")
    entrada, salida = DATOS / f"busquedas-{marca}.txt", DATOS / f"negocios-{marca}.json"
    entrada.write_text("\n".join(f"{s} en {z}" for z in zonas for s in sectores) + "\n", encoding="utf-8")
    opciones = ["-lang", "es", "-depth", str(a.profundidad), "-c", str(a.paralelo),
                "-extra-reviews", "-json", "-exit-on-inactivity", "3m"]
    if a.programa:
        orden = [a.programa, "-input", str(entrada), "-results", str(salida)] + opciones
    else:
        orden = ["docker", "run", "--rm", "-v", "gmaps-playwright-cache:/opt", "-v", f"{DATOS}:/out", IMAGEN,
                 "-input", f"/out/{entrada.name}", "-results", f"/out/{salida.name}"] + opciones
    print(f"{len(zonas) * len(sectores)} búsquedas. Puedes parar con Ctrl+C: se analiza lo que haya.")
    fallo = 0
    try:
        fallo = subprocess.run(orden).returncode
    except FileNotFoundError:
        sys.exit("No encuentro Docker. Instala Docker Desktop y ábrelo, o usa --programa con el extractor descargado.")
    except KeyboardInterrupt:
        print("\nParado.")
    if not salida.exists() or not salida.stat().st_size:
        sys.exit("El extractor no ha devuelto negocios. Mira el mensaje de arriba (¿está Docker abierto?).")
    if fallo:
        print(f"Aviso: el extractor terminó con error {fallo}; el resultado puede estar incompleto.")
    generar([str(salida)], a.salida)


def tel_bonito(t):
    d = re.sub(r"\D", "", t)
    if len(d) == 11 and d.startswith("34"):
        d = d[2:]
    return f"{d[:3]} {d[3:5]} {d[5:7]} {d[7:]}" if len(d) == 9 else d


def celda(v):
    """Evita que Excel ejecute como fórmula un texto venido de internet."""
    s = str(v)
    return "'" + s if s.startswith(("=", "+", "-", "@", "\t", "\r")) else s


def generar(rutas, salida):
    negocios = [analizar(n) for n in cargar(rutas)]
    leads = sorted((n for n in negocios if n["quejas"]), key=lambda n: (n["prioridad"] == "Revisar", -n["puntos"], -len(n["quejas"])))
    total_r = sum(len(n["resenas"]) for n in negocios)
    out = Path(salida)
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "leads.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=";")
        w.writerow(["Prioridad", "Puntos", "Negocio", "Sector", "Ciudad", "Teléfono", "Web", "Producto", "Quejas",
                    *ETIQUETAS.values(), "Última queja", "Frase", "Nota Google", "Nº reseñas", "Reserva online",
                    "Google Maps", "Guion"])
        for n in leads:
            w.writerow([celda(x) for x in (
                n["prioridad"], n["puntos"], n["nombre"], n["sector"], n["ciudad"], tel_bonito(n["telefono"]), n["web"],
                n["producto"], n["claras"], *n["conteo"].values(), max(q["fecha"] for q in n["quejas"]),
                n["quejas"][0]["frase"], str(n["nota"]).replace(".", ","), n["num_resenas"],
                "Sí" if n["reserva_online"] else "No", n["maps"], n["guion"])])
    campos = ("id", "nombre", "sector", "ciudad", "direccion", "web", "maps", "nota", "num_resenas",
              "reserva_online", "puntos", "prioridad", "producto", "conteo", "guion")
    filas = [{**{c: n[c] for c in campos}, "telefono": tel_bonito(n["telefono"]), "leidas": len(n["resenas"]),
              "quejas": [{k: q[k] for k in ("frase", "cats", "estrellas", "fecha")} for q in n["quejas"][:8]],
              "total": len(n["quejas"]), "claras": n["claras"]} for n in leads]
    datos = json.dumps({"leads": filas, "etiquetas": ETIQUETAS, "negocios": len(negocios), "resenas": total_r,
                        "fecha": datetime.now().strftime("%d/%m/%Y")}, ensure_ascii=False).replace("<", "\\u003c")
    html = (AQUI / "plantilla.html").read_text(encoding="utf-8").replace("__DATOS__", datos)
    (out / "informe.html").write_text(html, encoding="utf-8")
    print(f"{len(negocios)} negocios, {total_r} reseñas leídas, {sum(n['claras'] > 0 for n in leads)} con quejas claras "
          f"({sum(n['prioridad'] == 'Alta' for n in leads)} de prioridad alta) y {sum(not n['claras'] for n in leads)} por revisar.")
    if negocios and not total_r:
        print("Aviso: el fichero no trae ninguna reseña. No significa que no haya quejas.")
    publicadas = sum(n["num_resenas"] for n in negocios)
    if total_r and publicadas > total_r * 5:
        print(f"Aviso: solo se ha leído el {100 * total_r / publicadas:.1f}% de las {publicadas} reseñas publicadas. "
              "Faltarán negocios con quejas.")
    print(f"Informe: {out / 'informe.html'}\nExcel:   {out / 'leads.csv'}")


def main():
    p = argparse.ArgumentParser(description="Captador de clientes de Inveconnect")
    s = p.add_subparsers(dest="orden", required=True)
    b = s.add_parser("buscar", help="extrae negocios de Google Maps y los analiza")
    b.add_argument("--zona", required=True, help="una o varias, separadas por comas")
    b.add_argument("--sectores", default="", help="separados por comas; por defecto, 10 sectores con citas")
    b.add_argument("--profundidad", type=int, default=2, help="más = más negocios por búsqueda y más tiempo")
    b.add_argument("--paralelo", type=int, default=1)
    b.add_argument("--programa", help="ruta del extractor si no usas Docker")
    n = s.add_parser("analizar", help="analiza JSON ya descargados (extractor o Apify)")
    n.add_argument("ficheros", nargs="+")
    for x in (b, n):
        x.add_argument("--salida", default=str(DATOS / "informe"))
    a = p.parse_args()
    if a.orden == "buscar":
        return buscar(a)
    rutas = [r for f in a.ficheros for r in (glob.glob(f) or [f])]
    faltan = [r for r in rutas if not os.path.isfile(r)]
    if faltan:
        sys.exit("No existe: " + ", ".join(faltan))
    generar(rutas, a.salida)


if __name__ == "__main__":
    main()
