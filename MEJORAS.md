# Travel Wizard — 200 mejoras sustanciales

Pedido de Gonzalo (9 nov 2026): «la mejor de todas» las apps de este tipo, para venderla y atraer sponsors. Se resuelven **en orden**, varias por día. Cada ítem hecho se tilda con la versión: `- [x] 12. … (v0.6)`. Si Gonzalo deja sugerencias (comentarios en la página o en el chat), van primero.

## A. Primera impresión, marca y navegación (1–20)
- [x] 1. Pantalla «Novedades y hoja de ruta»: versión, qué cambió en cada versión, cuántas de las 200 mejoras están hechas, créditos, fuentes de datos y aviso legal. (v0.5)
- [x] 2. «Mis viajes» con cuenta regresiva (faltan N días / en viaje / terminado), ordenados por fecha y separados en próximos y pasados. (v0.5)
- [x] 3. Inspiración en el inicio: destinos sugeridos (playa, nieve, ciudades, naturaleza, con chicos) que con un toque precargan el asistente. (v0.5)
- [x] 4. Panel «Resumen» arriba del viaje: cuenta regresiva, próximo evento, valijas listas en %, presupuesto y accesos rápidos. (v0.5)
- [x] 5. Editar viaje sin rehacerlo: nombre, fecha de salida, viajeros, intereses, ritmo y presupuesto (reacomoda itinerario, valijas y alertas). (v0.5)
- [x] 6. Duplicar un viaje (para repetirlo otro año o usarlo de plantilla). (v0.5)
- [x] 7. Logo definitivo (brújula + estrella de mago) en SVG con variantes clara/oscura, ícono de app y favicon embebidos. (v0.6)
- [x] 8. Portada con animación sutil (estrellas que titilan, brújula que gira al cargar) y foto destacada del próximo viaje. (v0.6)
- [x] 9. Pantalla de carga «el mago está armando tu viaje» con pasos animados y datos curiosos del destino. (v0.6)
- [x] 10. Barra superior con buscador global (viajes, días, reservas, lugares). (v0.9)
- [x] 11. Navegación por la URL (#viaje, #reservas…) para que «atrás» del celular funcione como se espera. (v0.10)
- [x] 12. Transiciones suaves entre pestañas y tarjetas con aparición escalonada. (v0.11)
- [x] 13. Estados vacíos ilustrados (sin reservas, sin viajes, sin clima) con el siguiente paso claro. — v0.12
- [x] 14. Diseño de escritorio de dos columnas (itinerario + mapa fijo) y tablet horizontal. — v0.13
- [x] 15. Tipografía y espaciado revisados para lectura en el sol (contraste AA en todo). — v0.14
- [x] 16. Selector de color de acento por viaje (cada viaje con su paleta, como las bitácoras). — v0.15
  - Arreglo v0.16 (21 nov 2026): contraste AA del numerito de Alertas y de la píldora «en viaje» (aparecían según la fecha y fallaban AA).
- [x] 17. Modo «presentación» del viaje para mostrar a la familia (pantalla completa, día por día, con fotos grandes). — v0.17
- [x] 18. Tutorial de 3 tarjetas la primera vez que se abre la app. — v0.18
- [x] 19. Atajos de teclado en escritorio (N nuevo viaje, 1–5 pestañas, / buscar). — v0.19
- [x] 20. Ajustes: tema, moneda por defecto, unidades (°C/°F, km/mi), formato 24 h, borrar todos los datos. — v0.20

## B. Sponsors, publicidad y negocio (21–40)
- [x] 21. Espacios para sponsors nativos y elegantes («Patrocinado») en Inicio, Reservas, Valijas y Alertas, configurables desde un catálogo; mientras no haya sponsors, «Tu marca acá». (v0.5)
- [x] 22. Página «Para marcas»: qué es la app, a quién llega, formatos publicitarios disponibles y contacto comercial. (v0.5)
- [x] 23. Sponsors segmentados por contexto: destino, tipo de viajero (familia, pareja), intereses y presupuesto (sin datos personales). — v0.21
- [x] 24. Formato «Recomendado por» dentro del itinerario (restaurante, excursión o tienda sponsor en el día que corresponde), siempre marcado. — v0.22
- [x] 25. Ítems patrocinados en la valija (protector solar, adaptador, seguro) con enlace a la marca. — v0.23
- [x] 26. Medición propia y anónima de impresiones y clics por sponsor (sin cookies de terceros) con reporte exportable para el anunciante. — v0.24 (necesita: servidor propio para sumar los datos de todos los usuarios)
- [x] 27. Enlaces de afiliado configurables (Booking, GetYourGuide, Skyscanner, Rentalcars, seguros, eSIM) desde un solo lugar. (v0.25)
- [x] 28. Comparador de seguros de viaje y eSIM como bloque comercial en Reservas. (v0.27)
- [x] 29. Plan Premium: más viajes, IA ilimitada, bitácora exportable sin marca, viaje compartido; pantalla de planes. *(v0.28: pantalla de Planes con Gratis/Premium, mensual/anual, comparación y «Avisame cuando esté»; necesita: precios, pasarela de pago y servidor que confirme el pago; las funciones Premium llegan con sus mejoras)*
- [x] 30. Límite gratuito amable (ej.: 3 viajes activos) con invitación a Premium. — v0.29 (en la versión de prueba el tope avisa y deja «Crear igual»; `PLANS.free.strict=true` lo vuelve firme cuando Premium se pueda comprar)
- [x] 31. Código de descuento / cupón de lanzamiento. — v0.30 (02/12/2026)
- [x] 32. Programa «Invitá a un amigo» con enlace propio. — v0.31 (premios: necesita cuentas y servidor)
- [x] 33. Marca blanca para agencias de viaje: logo, colores y datos de contacto de la agencia. — v0.32 (04/12/2026; la marca queda en el dispositivo: entregarla al cliente llega con la 34)
- [x] 34. Modo agencia: armar viajes para clientes y entregarlos como bitácora con la marca de la agencia. — v0.36 (12/12/2026; cliente por viaje + bitácora .html con la marca; falta: varios usuarios/cuentas de agencia y cobrar el plan de agencias)
- [x] 35. Página de venta (landing) dentro de la app: beneficios, capturas, testimonios reales cuando existan, preguntas frecuentes. **(v0.37)**
- [x] 36. Términos de uso, política de privacidad y aviso de publicidad (borradores para revisar con un abogado). **(v0.38)**
- [x] 37. Consentimiento de publicidad personalizada y opción de desactivarla. **(v0.39)**
- [x] 38. Kit de prensa descargable (logo, capturas, descripción corta y larga). **(v0.40)**
- [x] 39. Banner de sponsor principal del viaje («Este viaje te lo acerca…») en la bitácora exportable. **(v0.41; necesita: un acuerdo con una marca)**
- [x] 40. Panel interno de sponsors (alta, vigencia, segmentación, creatividades) guardado en un JSON editable. **(v0.42; el panel es por dispositivo: para publicar se sube sponsors.json al repo)**

## C. Asistente (41–55)
- [x] 41. Fechas flexibles: «en marzo, 10 días» o «finde largo» además de fecha exacta. **(v0.43)**
- [x] 42. Calendario visual para elegir salida y vuelta. **(v0.44)**
- [x] 43. Edad exacta de cada chico (no solo grupo) para afinar actividades y valija. **(v0.45)**
- [x] 44. Necesidades especiales: cochecito, movilidad reducida, mascotas, dieta (vegetariano, celíaco), miedo a volar. **(v0.46)**
- [x] 45. Tipo de alojamiento preferido (hotel, depto, camping, all inclusive) y zona (centro, tranquila). **(v0.47)**
- [x] 46. Medio de transporte preferido entre ciudades (avión, tren, auto propio, auto alquilado, micro). **(v0.48)**
- [x] 47. Peso de cada interés (un poco / mucho) con deslizadores. **(v0.49)**
- [x] 48. «Sorprendeme»: el asistente propone destinos según presupuesto, fechas e intereses. **(v0.50)**
- [x] 49. Orden de ciudades arrastrable y sugerencia del orden más lógico por distancia. **(v0.51; falta reordenar desde ✏️ Editar de un viaje armado)**
- [ ] 50. Sugerir cuántas noches por ciudad según tamaño e intereses.
- [ ] 51. Viaje en ruta (road trip) con paradas intermedias sugeridas.
- [ ] 52. Guardar el borrador del asistente si se cierra a la mitad.
- [ ] 53. Asistente conversacional opcional («contame tu viaje» en texto libre → completa el formulario).
- [ ] 54. Hora de llegada y de salida del primer y último día para no cargar actividades imposibles.
- [ ] 55. Resumen final antes de crear («Esto es lo que voy a armar») con edición rápida.

## D. Itinerario (56–85)
- [ ] 56. Arrastrar y soltar actividades entre horarios y entre días.
- [ ] 57. Horarios realistas: duración estimada de cada actividad y tiempo de traslado entre una y otra.
- [ ] 58. Horarios de apertura y días de cierre (con aviso «verificar»), evitando lunes de museos cerrados.
- [ ] 59. Comidas en el itinerario: desayuno, almuerzo y cena sugeridos cerca de lo que se visita.
- [ ] 60. Vista línea de tiempo del día (estilo agenda por horas).
- [ ] 61. Vista calendario de todo el viaje (semana o mes).
- [ ] 62. Plan B por lluvia: cada día con alternativa bajo techo lista para cambiar con un toque.
- [ ] 63. «Día libre» o «medio día de descanso» automático en viajes largos o con chicos chicos.
- [ ] 64. Siesta de los chicos: bloque de descanso en el mediodía cuando hay bebés.
- [ ] 65. Excursiones de día completo fuera de la ciudad (más allá de 10 km).
- [ ] 66. Fijar actividades (candado) para que «Rearmar» no las mueva.
- [ ] 67. Notas, links y fotos propias en cada actividad.
- [ ] 68. Marcar favoritos y «quiero ir si sobra tiempo» (lista de espera por ciudad).
- [ ] 69. Barrios sugeridos para caminar, con recorrido.
- [ ] 70. Eventos en las fechas del viaje (festivales, ferias, partidos, conciertos) con enlace a la fuente.
- [ ] 71. Feriados locales y horarios especiales en las fechas del viaje.
- [ ] 72. Puesta y salida del sol de cada día (y sugerencia de mirador al atardecer).
- [ ] 73. Esfuerzo físico por día (pasos/km estimados) con aviso si es mucho para chicos o mayores.
- [ ] 74. Costo estimado por día según las actividades elegidas.
- [ ] 75. Indicador de equilibrio del día (cultura / naturaleza / descanso).
- [ ] 76. Itinerario para imprimir (una hoja por día).
- [ ] 77. Modo «hoy» durante el viaje: qué sigue ahora, cómo llegar y cuánto falta.
- [ ] 78. Diario de viaje: qué hicimos, fotos y puntaje de cada lugar.
- [ ] 79. Reprogramación inteligente si se cancela algo o llueve (mueve el resto sin romper el día).
- [ ] 80. Actividades para chicos destacadas con edad recomendada.
- [ ] 81. Sugerencias de tiempo con entradas sacadas antes (sitios que se agotan).
- [ ] 82. Traslado aeropuerto–alojamiento el día de llegada con opciones.
- [ ] 83. Último día armado según la hora del vuelo de vuelta (y dónde dejar las valijas).
- [ ] 84. Comparar dos versiones del itinerario y quedarse con la mejor.
- [ ] 85. Deshacer / rehacer cambios del itinerario.

## E. Lugares y contenido (86–100)
- [ ] 86. Popularidad real (visitas de Wikipedia) para ordenar lo imperdible primero.
- [ ] 87. Ficha completa del lugar: fotos grandes, historia, cómo llegar, consejos, horarios, precio orientativo.
- [ ] 88. Galería de fotos por destino en la portada del viaje.
- [ ] 89. Guía rápida de cada destino: moneda, enchufe, idioma, propinas, seguridad, agua potable, frases útiles.
- [ ] 90. Platos típicos para probar en cada ciudad.
- [ ] 91. Compras típicas y dónde conseguirlas (para el perfil shopping).
- [ ] 92. Mejor época para visitar y qué esperar del clima en las fechas elegidas.
- [ ] 93. Contenido curado a mano para los 30 destinos más elegidos por argentinos (más preciso que el automático).
- [ ] 94. Filtro de lugares por categoría, costo y bajo techo en «Agregar actividad».
- [ ] 95. Buscar un lugar por nombre y agregarlo al día.
- [ ] 96. Reseñas propias de los usuarios (cuando haya cuentas).
- [ ] 97. Accesibilidad de cada lugar (silla de ruedas, cochecito) cuando haya datos.
- [ ] 98. Fotos dentro de Claude mediante imágenes embebidas o ilustraciones por categoría.
- [ ] 99. Mejor clasificación de lugares (menos lugares irrelevantes) con reglas y revisión de Claude.
- [ ] 100. Datos curiosos y «sabías que…» para chicos en cada lugar.

## F. Mapa y traslados (101–112)
- [ ] 101. Mapa por día con el recorrido dibujado en orden.
- [ ] 102. Botón «Cómo llegar» con Google Maps / Apple Maps / Waze desde la ubicación actual.
- [ ] 103. Alojamiento en el mapa y distancias desde el alojamiento a cada actividad.
- [ ] 104. Orden óptimo de visitas del día (ruta más corta).
- [ ] 105. Tiempo y costo estimado de cada traslado entre ciudades (avión, tren, micro, auto).
- [ ] 106. Road trip: kilómetros, horas de manejo, peajes y paradas para cargar nafta y comer.
- [ ] 107. Mapa de todo el viaje con las ciudades y la ruta (como en las bitácoras de Europa).
- [ ] 108. Mapas sin conexión: guardar las zonas del viaje para usar sin datos.
- [ ] 109. Transporte público de cada ciudad: tarjeta, apps, precios orientativos.
- [ ] 110. Distancias en el itinerario entre actividades consecutivas.
- [ ] 111. Capas del mapa: comida, compras, farmacias, cajeros, baños públicos.
- [ ] 112. Compartir la ubicación de un punto de encuentro con el grupo.

## G. Reservas (113–127)
- [ ] 113. Paquetes mixtos en un mismo mail (vuelo + hotel de Despegar) y varios hoteles en un mail.
- [ ] 114. Probar y ajustar el lector con mails reales (Aerolíneas, LATAM, Booking, Airbnb, Despegar, Flybondi, JetSMART).
- [ ] 115. Tarjeta de embarque con código QR guardada y visible sin conexión.
- [ ] 116. Estado del vuelo y cambios de puerta (cuando haya servicio con clave en el servidor).
- [ ] 117. Línea de tiempo de reservas para ver huecos (noches sin alojamiento, tramos sin transporte).
- [ ] 118. Alertas de inconsistencias: hotel que no coincide con la ciudad del día, vuelo después del check-out, etc.
- [ ] 119. Documentos de viaje (pasaportes, seguro, vacunas) con vencimiento y aviso.
- [ ] 120. Políticas de cancelación con fecha límite y alerta antes de que venza.
- [ ] 121. Reenviar un mail a una dirección propia y que la reserva se cargue sola (requiere servidor).
- [ ] 122. Previsualización de PDF adjuntos dentro de la app.
- [ ] 123. Foto del comprobante con lectura de texto (OCR) para cargar la reserva.
- [ ] 124. Contactos útiles por reserva (teléfono del hotel, anfitrión, aerolínea) con botón de llamar.
- [ ] 125. Reservas de restaurantes y entradas con horario dentro del día.
- [ ] 126. Pasajeros por reserva (quién viaja en cada vuelo) y asientos.
- [ ] 127. Exportar todas las reservas en un PDF/resumen para tener a mano.

## H. Alertas (128–137)
- [ ] 128. Alertas configurables (cuánto antes avisar, cuáles activar).
- [ ] 129. Aviso de clima extremo en los días del viaje.
- [ ] 130. Recordatorio de vencimiento de pasaporte y de trámites (visas, ETIAS, ESTA) con enlace oficial.
- [ ] 131. Recordatorio de vacunas recomendadas con enlace oficial (sin indicaciones médicas propias).
- [ ] 132. Avisos de cambio de huso horario y de hora de llegada local.
- [ ] 133. Notificaciones push reales con la app cerrada (PWA).
- [ ] 134. Resumen diario durante el viaje («hoy: …») a la mañana.
- [ ] 135. Alerta de cierre de la valija (24 h antes) con lo que falta tildar.
- [ ] 136. Alerta de límite de equipaje y peso según la aerolínea cargada.
- [ ] 137. Calendario sincronizado que se actualiza solo (suscripción .ics).

## I. Valijas (138–147)
- [ ] 138. Valija por tipo de bulto: de mano, despachada, mochila de cada viajero.
- [ ] 139. Reglas de equipaje de mano (líquidos, baterías) con aviso.
- [ ] 140. Plantillas propias reutilizables («lo que siempre llevo»).
- [ ] 141. Cantidades ajustables con + y − en cada ítem.
- [ ] 142. Lista de compras previas al viaje (lo que falta conseguir).
- [ ] 143. Valija de vuelta: qué compré y qué no puede viajar.
- [ ] 144. Checklist de la casa antes de salir (llaves, gas, plantas, mascotas).
- [ ] 145. Checklist de documentos por persona (DNI, pasaporte, permiso de viaje de menores, carnet de conducir internacional) con enlace oficial.
- [ ] 146. Repartir ítems compartidos entre viajeros («quién lleva el secador»).
- [ ] 147. Sugerencias por actividad específica (nieve, buceo, trekking de varios días).

## J. Presupuesto y gastos (148–162)
- [ ] 148. Registro de gastos reales durante el viaje (monto, categoría, quién pagó, foto del ticket).
- [ ] 149. Presupuesto vs. gastado por categoría con gráfico.
- [ ] 150. Tipo de cambio configurable y conversión entre monedas (ARS, USD, EUR, BRL…).
- [x] 151. División de gastos entre viajeros o familias («quién le debe a quién»). — v0.35 (09/12/2026, pedido 3 de Gonzalo: gastos compartidos tipo Splitwise en Presupuesto, por moneda, con la menor cantidad de pagos)
- [ ] 152. Presupuesto por día y alerta si un día se pasa.
- [ ] 153. Costos de referencia por destino (más precisos que el promedio por nivel), siempre como orientativos.
- [ ] 154. Costo total del transporte y alojamiento tomado de las reservas en todas las monedas.
- [ ] 155. Propinas e impuestos locales a tener en cuenta (con enlace a la fuente).
- [ ] 156. Medios de pago recomendados por destino (efectivo, tarjeta, billeteras) como recordatorio.
- [ ] 157. Ahorro previo: cuánto ahorrar por mes hasta la fecha del viaje.
- [ ] 158. Exportar gastos a planilla (CSV).
- [ ] 159. Escenarios: «¿y si bajo a Mochilero 2 días?» con impacto en el total.
- [ ] 160. Gastos fijos de antes del viaje (pasaporte, seguro, valijas nuevas).
- [ ] 161. Resumen final del viaje: cuánto se gastó y en qué.
- [ ] 162. Integración opcional con la app «Control Mensual» (exportar los gastos del viaje).

## K. Compartir, grupo y recuerdos (163–175)
- [ ] 163. Bitácora exportable en HTML con el formato de las bitácoras de Gonzalo (portada, alojamiento, mapa, clima, transporte, valijas por persona, itinerario con fotos).
- [x] 164. Compartir el viaje en solo lectura con un enlace. — v0.34 (08/12/2026, pedido 2 de Gonzalo: enlace con el viaje adentro, texto completo y archivo; sin servidor)
- [ ] 165. Viaje compartido editable por todo el grupo (cada uno tilda su valija).
- [ ] 166. Votación del grupo entre actividades o destinos.
- [ ] 167. Roles: organizador, viajero, solo ver.
- [ ] 168. Resumen lindo para WhatsApp e Instagram (imagen del día o del viaje).
- [ ] 169. Álbum de fotos del viaje ordenado por día y lugar.
- [ ] 170. Libro de recuerdos al final (PDF con fotos, mapa y anécdotas).
- [ ] 171. Postal digital desde cada destino.
- [ ] 172. Juegos y desafíos para chicos durante el viaje (búsqueda del tesoro por lugares).
- [ ] 173. Estadísticas de viajero (países, ciudades, km recorridos) y mapa de «dónde estuve».
- [ ] 174. Compartir el itinerario con un familiar que se queda (contactos de emergencia y dónde estamos cada día).
- [ ] 175. Importar una bitácora vieja (como las de Europa o Iguazú) para tenerla en la app.

## L. Calidad: app instalable, velocidad, accesibilidad, idiomas y privacidad (176–200)
- [ ] 176. App instalable (PWA): manifest, íconos y pantalla de inicio propia.
- [ ] 177. Funciona sin conexión durante el viaje (service worker con caché de lo ya visto).
- [ ] 178. Hosting propio con dominio (GitHub Pages u otro) para que funcione completa con fotos y mapa.
- [ ] 179. Versión en inglés.
- [ ] 180. Versión en portugués.
- [ ] 181. Accesibilidad: lectores de pantalla, foco visible, tamaños de toque, textos alternativos.
- [ ] 182. Tamaño de letra ajustable.
- [ ] 183. Rendimiento: carga diferida de fotos, menos re-renderizados, inicio en menos de 1 segundo.
- [ ] 184. Fotos optimizadas por tamaño de pantalla.
- [ ] 185. Copia de seguridad automática y restauración de todos los viajes.
- [ ] 186. Sincronización entre celular y compu (con cuenta, requiere servidor).
- [ ] 187. Cuentas de usuario e inicio de sesión (Google / Apple / mail).
- [ ] 188. Servidor propio con IA para la versión que se venda (clave protegida del lado del servidor).
- [ ] 189. Manejo de errores amable con reintentos y aviso cuando falla un servicio.
- [ ] 190. Migración de datos entre versiones sin perder nada (con prueba automática).
- [ ] 191. Pruebas automáticas guardadas en el proyecto (tests.py) que se corren en cada versión.
- [ ] 192. Revisión de seguridad: escapado de textos, enlaces externos seguros, nada sensible en la URL.
- [ ] 193. Privacidad: los datos quedan en el dispositivo; botón para exportar y borrar todo.
- [ ] 194. Métricas de uso anónimas y opcionales para mejorar la app.
- [ ] 195. Ayuda y preguntas frecuentes dentro de la app.
- [ ] 196. Formulario de sugerencias dentro de la app.
- [ ] 197. Tienda de apps: empaquetado para App Store y Google Play a partir de la PWA.
- [ ] 198. Registro de marca y derechos de autor (checklist de trámites para Gonzalo).
- [ ] 199. Optimización para buscadores de la página pública (título, descripción, vista previa al compartir).
- [ ] 200. Auditoría final de diseño y usabilidad con pruebas en iPhone, Android y escritorio.
