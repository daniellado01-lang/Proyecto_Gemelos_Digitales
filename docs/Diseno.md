# Diseño del gemelo digital de bicicletas compartidas

**Daniel Lado Figueroa · UIE · Empresa Inteligente y Gemelos Digitales**

## 1. Alcance y concepto de operación

A las seis de la tarde un operador dispone de una furgoneta y puede hacer un traslado antes de que termine el turno. Una estación con tres bicis podría necesitarlas todas en los próximos minutos. Elegirla solo por encontrarse cerca de la estación receptora deja fuera la mitad de la decisión. El servicio calcula qué pasa en ambos extremos y permite mantener las bicicletas donde están.

El activo representa diez estaciones próximas al Ferry Building, en San Francisco. Conserva los movimientos que cruzan el límite de la zona. La persona responsable del reparto elige el número de bicicletas, revisa los escenarios y autoriza una orden. El responsable técnico mantiene la fuente de datos y repite la validación al cambiar la configuración. El alcance termina en un único viaje, con hasta seis bicicletas, durante media hora.

**Figura 1. Escenario operativo (OV-1). Elaboración propia.**

```mermaid
flowchart TD
    H["Estaciones, viajes y ocupación históricos"] --> A["Activo simulado"]
    A --> C["Conector HTTP"]
    C --> L["Archivo de telemetría SQLite"]
    L --> P["Estado y calidad"]
    P --> M["Comparación de escenarios"]
    M --> U["Operador de reequilibrado"]
    U --> O["Orden con revisión del inventario"]
    O --> A
```

**Tabla 1. Capacidades por orden de uso. Elaboración propia.**

| Código | Capacidad | Decisión que facilita |
|---|---|---|
| C1 | Identificar el estado y la antigüedad de cada lectura | Determinar si se puede decidir con los datos disponibles |
| C2 | Anticipar salidas, llegadas y ocupación | Estimar el margen que queda en cada estación |
| C3 | Comparar el traslado con la inacción | Ver si la mejora compensa los minutos críticos que aparecen en otro punto |
| C4 | Autorizar el traslado y seguir la carga | Comprobar que la orden llega al activo simulado |
| C5 | Repetir y verificar el episodio | Revisar errores y preparar el siguiente despliegue |

El objetivo es alcanzar el nivel 4 de la guía en el entorno simulado, con recomendación y decisión humana. La red física aporta datos históricos. La decisión del operador modifica exclusivamente el inventario del simulador. El nivel 5 exigiría autonomía y aprendizaje continuo.

**Contraste del escenario con un usuario externo.** Marcos, hermano del autor, probó la demo de las 18:00. Al explicar su decisión escribió: «Sí, movería las tres bicicletas de Ferry Building a Steuart at Market». Identificó qué ganaba cada estación: en Steuart pudo haber bicicletas disponibles durante los 15 minutos en que habría estado vacía y en Ferry Building quedaron anclajes libres durante los 8 minutos en que habría estado llena. También siguió la furgoneta en el mapa y consultó su carga.

Marcos distinguió el resultado del episodio de la estimación previa: «En la prueba que vi se evitaron los 23 minutos críticos y, contando todos los escenarios, el ahorro medio fue de 7,40 minutos». Su comentario muestra que un usuario que probaba la demo por primera vez pudo interpretar ambos indicadores y justificar el traslado. Queda por contrastar su utilidad en el trabajo diario de un operador de reequilibrado.

## 2. Documentos y datos de referencia

Se han usado la guía de construcción de la asignatura, en particular los anexos 10.1 a 10.4, la rúbrica y los materiales de las sesiones 2 y 7. La primera orienta la separación entre percepción, transporte, almacenamiento, modelos y aplicación. La segunda ayuda a decidir qué tarea resuelve cada vista.

La fuente pública contiene tres archivos comprimidos del mismo año de servicio. El inventario aporta identificador, nombre, coordenadas y capacidad nominal. Los viajes aportan eventos de salida y llegada. Las mediciones de estado aportan existencias y plazas libres. El extractor comprueba el identificador de contenido Git de los tres archivos y conserva un subconjunto manejable. El repositorio incluye los datos derivados necesarios para la demo.

[Archivo de datos](https://github.com/TwinkleBill/babs_open_data_year_3) · [Estudio que identifica el archivo, sección 5.1](https://doi.org/10.3390/en12132578)

## 3. Decisiones de diseño

**Infraestructura.** Un portátil ejecuta dos servicios en contenedores o un único lanzador con dos servidores locales. Se usa la biblioteca estándar de Python en el camino de ejecución. La demo puede repetirse sin consultar un feed actual ni depender de las teselas de un mapa externo.

**Comunicaciones.** El conector consulta una instantánea del activo cada segundo. Elegí HTTP porque solo hay un activo externo y una orden necesita respuesta inmediata. MQTT y Node-RED serían apropiados para incorporar numerosas fuentes y consumidores. Aquí añadirían un broker y otro servicio que habría que arrancar en la defensa. La API y el conector tienen responsabilidades separadas.

**Tiempo.** El estado lleva la hora local histórica de San Francisco y el instante real de emisión en UTC. El receptor registra también su hora UTC. El episodio avanza un minuto simulado cada dos segundos reales. Pausar detiene el reloj del episodio y deja funcionando la telemetría. El periodo elegido transcurre en invierno y utiliza UTC−08:00.

**Persistencia.** SQLite guarda el mensaje recibido antes de calcular la calidad y servir el panel. El histórico contiene duplicados legítimos cuando el activo está en pausa. La clave de revisión identifica el estado lógico dentro de cada ejecución. El volumen conserva las lecturas después de parar los contenedores. El escenario empieza de nuevo al reiniciar el activo.

**Acceso.** Compose publica el panel en la interfaz local y mantiene el puerto del activo dentro de la red de servicios. El prototipo presupone un operador en un equipo de confianza. El protocolo local carece de TLS y de autenticación individual. Un despliegue compartido requeriría ambos controles y permisos diferenciados para lectura y actuación.

## 4. Arquitectura y maqueta

**Tabla 2. Componentes y servicios. Elaboración propia.**

| Componente | Entrada | Salida o función |
|---|---|---|
| Portátil y navegador | Interacción del operador | Panel, mapa y vista de anclajes |
| Preparación | Inventario, viajes y registros de estado | Diez estaciones, ocho semanas y fichero de métricas |
| Activo | Eventos de viaje y órdenes | Inventario, plazas, furgoneta y reloj |
| Conector | Instantánea HTTP | Registro bruto en SQLite y estado con Q/K |
| Modelo de flujo | Días laborables o fines de semana, hora y estación | Distribución conjunta de eventos en la zona |
| Simulador | Stock, capacidad, secuencia de viajes y decisión | Minutos de estación vacía o llena en cada alternativa |
| Panel | Estado, geometría y respuesta de los modelos | Comparación por estación y autorización |
| Volumen de datos | Mensajes con hora real de recepción | Últimas lecturas y copias de seguridad |

La jerarquía glTF organiza sistema, zona, estación y anclaje. Cada estación conserva su identificador de origen. Sus nodos emplean posiciones relativas al Ferry Building y la capacidad del inventario. En el panel, seleccionar una estación recupera el nodo, sus anclajes y su señal de bicicletas. Cada rectángulo representa un anclaje. Los ocupados muestran una bicicleta y los libres se ven vacíos. La fuente no identifica el anclaje físico que ocupa cada bicicleta. La colocación individual y las dimensiones son esquemáticas. Las coordenadas y capacidades sí proceden del inventario.

El mapa de OpenStreetMap sitúa las diez estaciones y permite seguir la furgoneta durante el traslado. Cuando alguien consigue retirar una bicicleta, aparece un icono que avanza por las calles. Al pulsarlo se ve quién la recogió, a qué hora y en qué estación. Por ejemplo, a las 18:03 Elena recoge la bici 334 en Clay at Battery. El historial recoge las salidas y devoluciones y se limpia al reiniciar. Los nombres son ficticios y las posiciones intermedias se simulan. Los datos históricos aportan las estaciones y las horas de los viajes, pero carecen de lecturas GPS. Por eso el panel muestra la posición simulada sin dibujar por adelantado el recorrido del ciclista.

## 5. Concepto de ejecución

1. El activo carga el estado de las diez estaciones a las 18:00 del 17 de febrero de 2016.
2. El conector archiva la primera muestra. El operador selecciona la donante y la receptora y pide una comparación.
3. El gemelo evalúa cada decisión con los mismos días históricos. Cuenta un minuto crítico por cada estación que termina ese minuto vacía o llena. Dos estaciones bloqueadas a la vez suman dos minutos.
4. Si el operador acepta, el activo comprueba origen, destino, cantidad, plazas y revisión. Una orden repetida con la misma clave conserva el efecto de la primera.
5. Las bicis pasan a la furgoneta. El vehículo parte del punto de recogida. La demora combina dos minutos de manipulación con el recorrido aproximado a 12 km/h. Si al llegar se han ocupado las plazas, la carga pendiente permanece a bordo y se intenta descargar en el siguiente minuto.
6. La referencia sin intervención recibe los mismos eventos. Al acabar se comparan los minutos críticos acumulados. Son resultados de una reconstrucción contrafactual del episodio.

El orden de eventos con igual minuto es determinista. Agotar existencias impide una salida adicional en esa estación. Los históricos solo describen viajes completados. El prototipo reproduce intentos de llegada y salida en cada extremo y satura el stock local. No sigue al ciclista que se desviaría a otra estación tras encontrarla llena, ni cancela automáticamente la llegada asociada a una salida histórica rechazada. Esta aproximación afecta a escenarios muy saturados.

El episodio dura 30 minutos. El contador «Sin mover bicis» suma un minuto por cada estación que acaba ese minuto vacía o llena. En el ejemplo, Steuart at Market permanece vacía del minuto 5 al 19 (15 minutos) y Ferry Building está llena del 23 al 30 (8 minutos). De ahí salen los 23 del panel. Si dos estaciones coinciden en esa situación, ambas suman. Al mover tres bicicletas de Ferry Building a Steuart at Market al principio, el mismo episodio termina con cero minutos críticos. La carga de la furgoneta se muestra aparte, en bicicletas.

## 6. Interfaces y calidad

**Tabla 3. Contrato del conector. Elaboración propia.**

| Operación | Contrato |
|---|---|
| GET /sample, activo | Lectura automática de una instantánea coherente |
| GET /state, gemelo | Última recepción, calidad, revisión e inventario |
| GET /history | Hasta 30 mensajes recibidos, del más reciente al más antiguo |
| GET /metrics | Resultados de validación de flujos y ocupación |
| POST /compare | Índices de origen y destino, cantidad. Devuelve media, dispersión, efecto por estación y versión |
| POST /move | Misma decisión, clave de orden y versión. Responde con el estado del activo |
| POST /start, /pause, /step, /reset | Control del episodio para la demostración |

Ejemplo de comparación de tres bicicletas desde la estación de índice 0 a la 1: `{"a":0,"b":1,"qty":3}`. El índice corresponde a la posición en el inventario publicado por el servicio. El catálogo conserva además el ID de origen.

**Tabla 4. Catálogo de señales. Elaboración propia.** El prefijo SF seguido del ID identifica la estación en la maqueta. Todas las lecturas se renuevan cada segundo de pared. V es el valor, Q indica si hubo comunicación y K recoge la coherencia del inventario.

| Señal | Tipo, unidad y rango | Elemento, origen y uso |
|---|---|---|
| SF.id.bikes | Entero, 0 a capacidad efectiva | Estación, stock del activo. Mapa, maqueta y ambos modelos |
| SF.id.docks | Entero, 0 a capacidad efectiva | Estación, diferencia entre capacidad y stock. Comprobación de descarga |
| SF.id.capacity | Entero, plazas | Estación, suma observada al inicio. Límite del simulador |
| SF.van.cargo | Entero, 0–6 bicis | Furgoneta, orden ejecutada. Seguimiento del traslado |
| SF.zone.score | Entero, 0–300 minutos de estación | Zona, simulador. Comparación acumulada |
| SF.zone.clock | Fecha ISO 8601 | Zona, reloj histórico. Alineación temporal |
| SF.zone.move | Orden por evento | Escritura autorizada de origen, destino y cantidad con revisión |

Si el conector pierde el activo, conserva la última muestra, marca Q como falsa y bloquea la comparación. La comprobación de K exige las diez estaciones y valores de stock dentro de sus capacidades. Ante una nueva lectura válida se recupera el estado. Un cambio de revisión invalida la autorización anterior.

## 7. Verificación y mantenimiento

La matriz de requisitos relaciona las capacidades de la tabla 1 con cada componente y su evidencia. Los ensayos automáticos comprueban el flujo HTTP completo, el rechazo de órdenes, la conservación de carga y el comportamiento ante una desconexión. La calibración y la evaluación temporal se detallan en las fichas de modelos.

El mantenedor técnico revisará cada nueva versión del inventario, ejecutará las pruebas al cambiar código y repetirá la validación si cambian la fuente, la zona o el horario. El operador comprobará la última recepción antes de cada sesión. Tras una incidencia se conserva el histórico, se anota el episodio y se reproduce la orden con el mismo inventario. El mantenimiento propuesto contempla una copia semanal durante el uso y una prueba mensual de restauración.

## 8. Notas y acrónimos

CONOPS describe cómo se utiliza el sistema. MAE es la media de los errores absolutos. El percentil P10 deja aproximadamente una décima parte de los escenarios por debajo de ese valor. Los percentiles de la demo resumen la dispersión de días históricos y no constituyen una garantía para una operación real. Un minuto de estación es una unidad acumulable entre estaciones.
