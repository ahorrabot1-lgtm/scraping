# Captador de clientes · Inveconnect

Busca negocios en Google Maps, lee sus reseñas y ordena los que reciben quejas porque no cogen el teléfono, no contestan mensajes o fallan con las reservas. Propone para cada uno la secretaria de voz, el chatbot de WhatsApp o el pack.

## Uso

Necesitas Python 3.11 o superior y Docker Desktop abierto. Desde esta carpeta:

```bash
python3 captador.py buscar --zona "Castellón de la Plana" --sectores "restaurante,peluquería"
```

En Windows, escribe `py` en lugar de `python3`. Sin `--sectores` busca en 10 sectores que trabajan con citas. Admite varias zonas separadas por comas. Con `--profundidad 5` saca más negocios y tarda más.

Los resultados quedan en `datos/informe/`:

- `informe.html`: fichas con las quejas, el guion de llamada, filtros y estado de cada contacto. El estado se guarda solo en ese navegador.
- `leads.csv`: lo mismo para Excel o tu CRM.

Para analizar un JSON ya descargado con este extractor o con el actor «Google Maps Scraper» de Apify:

```bash
python3 captador.py analizar descarga.json
```

## Cómo leer los resultados

- **Alta, Media y Baja** dependen del número de quejas, lo recientes que son, sus estrellas y el tamaño del negocio.
- **Revisar**: reseña de 1 o 2 estrellas que habla de llamadas, mensajes o citas, sin una queja clara. Léela antes de decidir.
- El detector usa reglas, no IA: se le escapan quejas dichas de forma rara y a veces se equivoca. Lee la reseña antes de llamar.
- Mira cuántas reseñas se han leído. Google puede bloquear la descarga completa y dejar solo unas 5 por negocio.

## Antes de contactar

- No envíes WhatsApp ni correos comerciales en masa: la LSSI (art. 21) exige permiso previo, también con empresas.
- Mejor visita o llamada individual al número del negocio. Consulta con tu asesor las llamadas a autónomos y marca «No contactar» si alguien lo pide.
- Las condiciones de Google no permiten extraer datos de Maps de forma automática. Hay riesgo de bloqueo; usa volúmenes pequeños.
- No subas `datos/` a internet. El informe no incluye quién escribió cada reseña, pero los JSON originales sí: bórralos cuando no los necesites.
