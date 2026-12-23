# Ruta 2: filtrado DNS

[English](02-dns-filtering.md) | Español | [Inicio en español](../README.es.md)

**Qué es:** un filtro DNS puede bloquear las consultas de dominios incluidos en
sus reglas, siempre que esas consultas le lleguen. No muestra todas las
conexiones del televisor: las respuestas en caché, otros servidores DNS o el
DNS cifrado pueden quedar fuera de su registro. No se modifica el software del
televisor. Se revierte recuperando los ajustes DNS anotados y retirando la lista.

**Qué no es:** un ajuste de privacidad del televisor. Es administración de red
y, según cómo lo montes, puede afectar a todos los dispositivos. No empieces en
una red compartida sin el acuerdo de todas las personas afectadas.

## Opciones de instalación

- **A. AdGuard Home en un equipo siempre encendido**, como una Raspberry Pi.
  Es la opción recomendada en esta ruta: tiene registro de consultas, necesario
  para la [ruta 3](03-observing-dns.md) (en inglés).
- **B. Pi-hole.** La misma idea.
- **C. Filtrado DNS en el router.** Solo si admite reglas por dispositivo.

Para una primera prueba, usa un servidor DNS dedicado al que solo consulte el
televisor. Poner un DNS manual en el televisor no aísla una lista que actives
en un AdGuard Home que ya usan otros dispositivos.

## La lista de bloqueo

Suscríbete, no la copies:

```text
https://raw.githubusercontent.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist/main/Blocked_Domains_AdGuard.txt
```

**Antes de añadirla, completa la
[comprobación previa](#prueba-solo-en-el-televisor-y-reversión).** Los nombres
de menú siguientes son los de la [guía en inglés](02-dns-filtering.md#the-blocklist);
tu versión puede mostrarlos traducidos o distintos.

- AdGuard Home: **Filters → DNS blocklists → Add blocklist → Add a custom
  list**, pega la dirección, guarda y pulsa **Update filters**.
- Pi-hole: **Lists** en v6, o **Group Management → Adlists** en v5; pega la
  dirección, guarda y actualiza con **Tools → Update Gravity** o `pihole -g`.

### Limita el filtro al televisor

En AdGuard Home, crear una entrada de cliente no basta para que una lista
descargada se aplique solo al televisor. La
[propuesta para asignar listas por cliente](https://github.com/AdguardTeam/AdGuardHome/pull/8274)
seguía abierta el 24 de noviembre de 2026, según la revisión de la guía en
inglés. La [documentación oficial de clientes](https://adguard-dns.io/kb/adguard-home/clients/)
describe reglas personalizadas con `client` o `ctag`, no esa asignación.

Usa una instancia separada solo para el televisor y cambia únicamente el DNS
del televisor. **Si no puedes, detente antes de activar la suscripción en un
servidor compartido.** No desactives la protección de los demás dispositivos
ni quites opciones a las reglas para sortear este límite.

Los grupos de Pi-hole son una configuración distinta, explicada en la
[guía en inglés](02-dns-filtering.md#limit-the-filter-to-the-tv-only). No los uses
en un Pi-hole compartido como sustituto de esta primera prueba.

## Prueba solo en el televisor y reversión

Es un procedimiento propuesto, no un resultado comprobado en un televisor.
Los nombres de menú y el comportamiento varían según el modelo y el firmware.

### Comprobación previa

Completa los puntos 1-4 antes de cambiar el DNS del televisor. Si no puedes, no
sigas.

1. **Anota el estado actual.** Modelo, firmware, si IP y DNS son automáticos o
   manuales, y cada dirección mostrada: IP, máscara, puerta de enlace y todos los
   servidores DNS. Anota también las listas activas del servidor. Guarda las
   direcciones en privado.
2. **Comprueba el streaming sin filtro.** Con el DNS original, abre la pantalla
   de inicio y cada aplicación que uses. Anota si carga, muestra las imágenes,
   permite buscar y reproduce un vídeo. Lo que ya falle no lo causa el filtro.
3. **Confirma que solo afecta al televisor.** El servidor de prueba debe estar
   dedicado a él. No cambies el DNS del router ni el de otros dispositivos.
4. **Elige cómo cambiar el DNS.** Consulta la sección siguiente y asegúrate de
   saber volver al modo original antes de empezar.
5. **Prueba primero sin la lista.** Apunta el televisor al servidor dedicado y
   repite el punto 2. Si funciona, añade la lista y repítelo otra vez. Así
   distingues un fallo del servidor de un bloqueo.

Tras cada cambio, busca en el registro del servidor dedicado una consulta
nueva del televisor y ninguna de otro dispositivo. Un registro vacío no
demuestra que el filtro funcione; consulta
[qué comprobar](../TROUBLESHOOTING.md#the-query-log-shows-no-traffic-from-the-tv)
(en inglés). Si para corregirlo hay que cambiar el router, detén la prueba.

### DNS automático o manual

- **Automático:** el televisor usa el DNS que le entrega la red. Cambiarlo en
  el router puede afectar a otros dispositivos, así que no sirve para esta prueba.
- **Manual:** se escribe en el televisor la dirección del servidor dedicado, que
  no debe cambiar durante la prueba. Si el televisor exige configurar toda la IP
  manualmente, confirma una dirección reservada para el televisor o una libre
  fuera del rango DHCP, junto con la máscara y la puerta de enlace correctas.
  No copies una IP dinámica no reservada a los ajustes manuales. Si no puedes
  confirmar una dirección segura, detén la prueba.
- **DNS secundario:** no añadas uno público como reserva. Las consultas que
  vayan a él quedan fuera del filtro y del registro.
- **Volver atrás:** si era automático, recupera el modo automático de IP y DNS;
  si era manual, escribe los valores originales. Retirar la lista no cambia
  el DNS del televisor.

### Matriz de reversión

| Situación | Primera acción | Después |
|---|---|---|
| Falla una aplicación o faltan imágenes | Reproduce el fallo y mira qué se bloqueó en ese momento | Permite solo el dominio más probable y repite la prueba. Si necesitas la aplicación ya, recupera el DNS anotado |
| No carga nada o el servidor DNS no responde | Recupera en el televisor el DNS anotado | Repite la comprobación inicial y repara el servidor con el televisor ya fuera de él |
| El fallo sigue tras recuperar el DNS | Compara todos los valores de red con los anotados | Apaga y enciende el televisor, y repite la prueba. Si continúa, no lo atribuyas solo al filtro |
| Otro dispositivo resulta afectado | Detén la prueba y deshaz el cambio de red que lo alcanzó | Retira la lista de cualquier servidor compartido y comprueba ese dispositivo |
| Terminas la prueba | Recupera primero el DNS anotado en el televisor | Repite la comprobación inicial; solo entonces retira la lista o apaga el servidor |
{:.responsive-cards}

Para aislar un bloqueo, sigue el
[procedimiento por aplicación](../TROUBLESHOOTING.md#an-app-stopped-loading-after-enabling-the-blocklist)
(en inglés). Anota qué falló y qué recuperaste en el
[protocolo de primera sesión](05-first-hardware-session.es.md).

## Alcance e historial de la lista

Las observaciones de su autor proceden de Hisense VIDAA en Europa/Alemania. El
autor comunica que YouTube y Netflix funcionan, no que lo hagan todas las
aplicaciones o modelos. El efecto en Toshiba sigue sin probarse aquí; consulta
el [registro de pruebas](../TESTING.md).

El autor también recoge fallos comunicados con Prime Video y waipu.tv y ha
dejado desactivadas por defecto algunas reglas. Consulta los
[casos conocidos](../TROUBLESHOOTING.md#an-app-stopped-loading-after-enabling-the-blocklist)
antes de permitir más dominios.

Esta página omite los recuentos de reglas porque cambian. Están, con fecha, en la
[instantánea en inglés](02-dns-filtering.md#upstream-snapshot-11-november-2026).
Para ver los cambios posteriores, abre el
[historial del archivo en GitHub](https://github.com/ipanalytics/Hisense-VIDAA-DNS-Clean-TV-Blocklist/commits/main/Blocked_Domains_AdGuard.txt):
cada entrada muestra su fecha y las reglas añadidas o retiradas. Actualizar la
suscripción también incorpora esos cambios.

## Otras listas y suplemento

Usa una sola lista para televisores cada vez y observa su efecto antes de
combinarla con otra. La guía en inglés compara
[otras listas de la comunidad](02-dns-filtering.md#other-community-lists) y explica
[el suplemento del proyecto](02-dns-filtering.md#the-supplement), que solo admite
dominios observados en el dispositivo, nunca supuestos.

## Avisos

- Bloquear a ciegas rompe funciones. Un mismo dominio puede servir imágenes,
  búsquedas o actualizaciones.
- El autor de la lista y justatv.eu advierten de que el televisor puede guardar
  telemetría mientras está bloqueada y enviarla después. Aquí es una hipótesis,
  no un comportamiento verificado.
- Si falla algo que necesitas, aplica la
  [matriz de reversión](#matriz-de-reversión).

Adaptación en español de la guía inglesa, revisada con ella el 23 de diciembre
de 2026. No añade pruebas en un televisor ni una revisión externa de las
fuentes. Si cambia la sección de prueba y reversión, actualiza ambas versiones.
