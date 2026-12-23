# Una aplicación falla con el filtro DNS: recupérala sin perder lo demás

[English](08-app-compatibility.md) | Español | [Compatibilidad por función](07-compatibility.es.md)

Esta página sirve para recuperar **una aplicación concreta** que dejó de
funcionar, total o parcialmente, después de activar una lista de bloqueo DNS.
Puedes seguirla sin leer las guías en inglés. No se ha hecho ninguna prueba
nueva en un televisor ni con una aplicación para escribirla.

La evidencia por aplicación, con modelo, firmware, fecha y límites, se mantiene
en un solo sitio: la **[tabla de evidencia, en inglés](08-app-compatibility.md)**.
Aquí no se copia, para que no haya dos versiones distintas. En esa tabla:

- **works (owner-reported)**: un propietario dice que le funcionó en su equipo.
- **broken (reported)**: una fuente describe un fallo, solo en lo que detalla.
- **untested**: no hay resultado registrado. No significa que falle ni que
  sea seguro.

Ningún estado se traslada por sí solo a otro modelo, región, firmware o
revisión de la lista.

## Antes de tocar nada

1. Anota qué falla exactamente: abrir la aplicación, iniciar sesión, ver
   carátulas, reproducir, avanzar, subtítulos o enviar desde el móvil.
2. Anota la URL de la lista, su revisión o la fecha de la última
   actualización, y tus ajustes DNS actuales. Son tu punto de retorno.
3. Comprueba si falla solo esa aplicación. Si fallan todas, revisa antes la
   conexión y el propio servidor DNS.
4. Si la red es compartida, no cambies su filtro sin el acuerdo de las
   personas que puedan verse afectadas.

No hace falta restablecer el televisor de fábrica, borrar los datos de la
aplicación, entrar en menús de servicio ni cambiar el firmware.

## Recupera la aplicación paso a paso

1. **Reproduce el fallo con el registro abierto.** En AdGuard Home o Pi-hole,
   abre el registro de consultas, limítalo al televisor y repite la misma
   acción.
2. **Busca los dominios bloqueados en ese momento.** Son candidatos, no
   culpables: que coincidan en el tiempo no demuestra la causa. Si no aparece
   ninguno, no añadas excepciones a ciegas; el fallo puede no ser del filtro.
3. **Comprueba la fecha de tu lista.** Si está desactualizada, refresca la
   suscripción y repite la acción antes de crear excepciones. Cuenta como un
   cambio: anótalo.
4. **Permite un solo dominio**, el candidato más probable, sin permitir todo
   su dominio superior. No edites la lista suscrita: usa una excepción propia,
   fácil de quitar, y limítala al televisor si tu filtro lo permite. Si no,
   afectará a todos los equipos que usen ese filtro.
5. **Cierra la aplicación, ábrela y repite la misma acción.** El televisor
   puede conservar un tiempo la respuesta DNS anterior; si nada cambia,
   reinícialo con normalidad y repite una vez.
6. **Si no mejora, quita la excepción** antes de probar el siguiente dominio.
   No las acumules.
7. **Si mejora, confírmalo:** quita la excepción, comprueba si vuelve el fallo
   y ponla de nuevo. Conserva solo el cambio mínimo que funcione.

Una excepción puede recuperar la función y también el tráfico o las
promociones que querías bloquear. Esa decisión es tuya.

**Si no encuentras la causa**, desactiva la lista y repite la acción. Si la
aplicación sigue fallando, es probable que la lista no sea el motivo. Para
volver del todo al estado anterior, quita la lista y restaura los ajustes DNS
que anotaste.

## Dos casos históricos comunicados por el proyecto original

Son informes ajenos sobre la lista de
[ipanalytics](https://github.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist).
**No son pruebas de este proyecto, reglas generales ni una lista de dominios
que debas permitir.** Úsalos solo si ves el mismo síntoma y el mismo dominio
bloqueado en tu registro.

### Prime Video sin carátulas ni partes de la interfaz

- **9 de noviembre de 2026:** fecha del informe. El autor lo documentó el 11
  de noviembre en
  [`045c377`](https://github.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist/commit/045c377)
  y lo relacionó con seis reglas de recomendaciones, que mantuvo activas:
  - `content-recommendation.hismarttv.com`
  - `api-recommendation.hismarttv.com`
  - `api-recommendation-eu.hismarttv.com`
  - `api-recommendation-em.hismarttv.com`
  - `detail-ui-eu.vidaahub.com`
  - `recommend-ui-eu.vidaahub.com`
- **29 de noviembre de 2026:** el autor comunicó que desactivar esas seis no
  bastaba, porque también estaba bloqueado `m.media-amazon.com`, que sirve las
  imágenes de Amazon. Dejó esa regla desactivada por defecto en
  [`a56cffeb`](https://github.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist/commit/a56cffeb).
- **Lo que no se sabe:** las fuentes citadas no precisan modelo, firmware ni
  región. No demuestra que falle la reproducción.

### waipu.tv no arranca, error W1

- **29 de noviembre de 2026:** el autor comunicó que bloquear
  `tvmodules-vidaa.vidaahub.com`, que también entrega módulos de aplicaciones,
  impedía arrancar waipu.tv. Desactivó la regla por defecto en el mismo cambio,
  `a56cffeb`.
- **Lo que no se sabe:** nuestra documentación no recoge modelo, firmware ni
  región. Un error W1 en tu equipo no demuestra por sí solo la misma causa.

Una lista suscrita puede haber cambiado desde esas fechas. Comprueba la
revisión que tienes instalada, no solo lo que dice esta página. El detalle
está en la
[nota sobre las versiones de la lista](02-dns-filtering.md#upstream-snapshot-11-november-2026)
y en la
[solución de problemas](../TROUBLESHOOTING.md#an-app-stopped-loading-after-enabling-the-blocklist),
ambas en inglés.

## Qué debes registrar

Copia esta ficha y escribe "desconocido" o "no probado" donde corresponda; un
campo vacío no cuenta como prueba superada.

```text
Fecha (sin hora):
Modelo exacto y región:
Firmware completo:
Aplicación y versión, si se ve:
Filtro DNS y versión:
URL de la lista y revisión o fecha de actualización:
Acción exacta que falla:
Resultado esperado:
Resultado observado antes del cambio:
Dominio bloqueado que coincide con el fallo:
Único cambio aplicado:
Resultado al repetir la misma acción:
¿Vuelve el fallo al quitar el cambio?:
Qué dejaste cambiado y qué revertiste:
Otras funciones afectadas:
Qué no probaste:
```

Que la aplicación se abra no demuestra que reproduzca vídeo. Anota cada
función por separado.

Antes de compartirla, quita credenciales, cuentas, direcciones IP o MAC,
nombres de equipos locales, horas exactas e identificadores largos. No
publiques el registro DNS completo: puede incluir la navegación de otras
personas. Para informar, consulta
[cómo compartir tus resultados](09-share-your-results.es.md) y la
[guía de contribución](../CONTRIBUTING.md#reporting-a-new-model), en inglés.

Repite la comprobación cuando cambien el firmware, la aplicación o la lista.
Un resultado antiguo conserva su fecha y su alcance; no pasa a ser actual.

Basada en la tabla inglesa y las notas del proyecto en `6bcd345`. Si esta
página y la tabla no coinciden sobre un resultado, prevalece la tabla.
