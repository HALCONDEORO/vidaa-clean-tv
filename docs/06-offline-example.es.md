# Prueba las herramientas DNS sin conexión

[English](06-offline-example.md) | Español | [Inicio en español](../README.es.md)

Estos ejemplos son datos inventados: no son una captura de un televisor real
ni una lista de bloqueo recomendada. Las direcciones y los dominios no
identifican ningún televisor ni servicio real. Ejecuta los comandos desde la
carpeta principal del repositorio con Python 3.10 o posterior. No necesitas
dependencias, credenciales, televisor, router ni peticiones de red.

¿Solo quieres ver cómo es un informe para compartir? Ve directamente a
[Genera y revisa un informe para compartir](#genera-y-revisa-un-informe-para-compartir).
En Windows, lee antes [Ejecútalo en Windows](#ejecútalo-en-windows).

Las herramientas y el informe muestran sus textos en inglés.

## Busca los identificadores de cliente sintéticos

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --clients
```

```text
client	queries	filtered
client:"192.0.2.50"	3	2
client:"192.0.2.99"	1	0
```

Estos identificadores salen de los datos inventados, no de detectar
dispositivos.

## Cuenta las consultas de un cliente sintético

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --client 192.0.2.50 --blocklist examples/synthetic-blocklist.txt
```

Resultado esperado (columnas separadas por tabuladores):

```text
domain	queries	already_blocked	seen_filtered
ads.example.com	2	yes	yes
video.example.net	1	no	no
```

## Observa la actividad a lo largo del tiempo

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --client 192.0.2.50 --timeline 60
```

```text
Timeline: 60-minute buckets (times in UTC)
bucket_start	total	filtered	unblocked
2026-10-01T09:00Z	2	2	0
2026-10-01T10:00Z	1	0	1
```

Los recuentos describen consultas DNS, no el contenido de los datos, y no
prueban que la telemetría se haya detenido.

## Consulta reglas candidatas, sin instalarlas

```sh
python3 scripts/classify_dns_log.py examples/synthetic-dns.json --client 192.0.2.50 --blocklist examples/synthetic-blocklist.txt --rules
```

```text
||video.example.net^
```

Un dominio sin bloquear no es automáticamente publicidad ni telemetría. Este
candidato es ficticio a propósito: no lo instales ni trates ningún resultado
candidato como una lista de bloqueo segura. Las reglas reales necesitan
observaciones, pruebas de funcionamiento y notas para revertirlas, hechas
con tu propio dispositivo.

## Genera y revisa un informe para compartir

Convierte el mismo registro inventado en una página HTML que se abre en el
navegador.

### Ejecútalo en Windows

Solo necesitas internet una vez, para obtener Python y los archivos.

1. Instala Python 3.10 o posterior desde [python.org](https://www.python.org/downloads/).
2. En la [página del proyecto](https://github.com/HALCONDEORO/vidaa-clean-tv),
   elige **Code > Download ZIP**. Después haz clic derecho en el ZIP y elige
   **Extraer todo**.
3. Abre la carpeta extraída hasta ver juntos `README.md`, `examples` y
   `scripts`. Haz clic en la barra de direcciones del Explorador de archivos,
   escribe `cmd` y pulsa Intro: la ventana de comandos se abre en esa carpeta.
4. Comprueba Python con `py --version`. Si no encuentra `py`, prueba
   `python --version` y usa `python` en su lugar.

En todos los comandos de esta página, cambia `python3` por `py`. El resto
queda igual: Python acepta las barras `/` en Windows. Para el informe:

```bat
py scripts/build_session_pack.py examples/synthetic-dns.json --blocklist examples/synthetic-blocklist.txt -o session-pack-example.html
```

### Genera el informe

En Linux o macOS:

```sh
python3 scripts/build_session_pack.py examples/synthetic-dns.json --blocklist examples/synthetic-blocklist.txt -o session-pack-example.html
```

```text
Wrote the session pack. No domain is named unless you used --name-domain; review the HTML before sharing.
```

El mensaje confirma que el informe está creado y te pide revisarlo antes de
compartirlo. Es `session-pack-example.html`, en la carpeta donde ejecutaste
el comando. Ábrelo con doble clic. Si repites el comando, se reemplaza ese
archivo. "No such file or directory" o "can't open file" significa que la
ventana no está en la carpeta que contiene `scripts`.

### Comprueba los números esperados

La tabla "Summary" debe mostrar exactamente esto (la columna central es una
traducción que no aparece en el informe):

| Texto del informe | Significado | This log |
|---|---|---|
| Queries | Consultas | 4 |
| Blocked | Bloqueadas | 2 (50.0%) |
| Unique domains in the log | Dominios únicos del registro | 3 |
| Blocklist matches (counted, not named) | Coincidencias con la lista (contadas, sin nombrar) | 1 (2 queries) |
| Other domains (counted, not named) | Otros dominios (contados, sin nombrar) | 2 (2 queries) |

La sección aparte «Coverage» describe las marcas de tiempo del registro, no
cuánto tiempo estuvo en uso el televisor. También debe aparecer "No domain is named in this report." (no se nombra
ningún dominio). La fecha es la del día en que lo generas. Si un número no
coincide, comprueba que usaste los dos archivos de ejemplo sin modificar.

Hay 4 consultas, no las 3 contadas antes para `192.0.2.50`, porque el
informe incluye **todos los clientes del registro**, no un solo dispositivo.

### Revisa antes de compartir

Este ejemplo se puede compartir porque es inventado. Con un informe de tu
propio registro, abre el HTML y comprueba:

- **Dominios nombrados ("Named domains"):** la sección debe estar vacía o
  mostrar solo nombres que añadiste a propósito con `--name-domain`.
- **Totales:** revelan cuánto se usa tu red. Si el registro incluye
  dispositivos de otras personas, los totales también; pregúntales antes.
- **Fecha:** el informe muestra el día en que se generó.
- **Nombre del archivo y capturas:** no pongas nombres ni direcciones en el
  nombre del archivo. Recorta la barra de direcciones del navegador, que
  puede mostrar tu nombre de usuario y tus carpetas.
- **Adjuntos:** comparte solo el HTML, nunca el registro original.
- **Afirmaciones:** preséntalo como recuentos DNS, no como prueba de que se
  probó un televisor, se eliminaron anuncios o se detuvo la telemetría.

Puedes borrar el informe de ejemplo al terminar. Para ver opciones y
límites, consulta [Comparte tus resultados](09-share-your-results.es.md).

## Siguientes pasos

Para tu propia captura, consulta la [ruta 3](03-observing-dns.md) (en inglés).
Guarda los registros privados solo en tu equipo. Para pruebas físicas, sigue
el [protocolo de primera sesión](05-first-hardware-session.es.md).
