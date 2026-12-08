# Informe de pruebas y sostenimiento

## Ensayo desde una copia limpia

Se exportaron los ficheros versionados con git archive a una carpeta temporal vacía de Windows. Desde esa copia se ejecutaron los diez tests, se arrancó el servidor y se reprodujo el episodio mediante HTTP. No se usaron los archivos comprimidos de origen ni la base de datos de desarrollo. La prueba funcionó con el subconjunto histórico que recibirá quien descargue el proyecto.

**Tabla 1. Comprobaciones ejecutadas el 5 de diciembre de 2026. Elaboración propia.**

| Ensayo | Resultado | Evidencia |
|---|---|---|
| Inventario, calibración y métricas | Correcto | Diez estaciones, seis semanas de calibración y contraste con la última media hora |
| Dinámica, carga y saturación | Correcto | Se verificó la carga durante el recorrido y la espera al llegar a una estación llena |
| Repetición y caducidad de órdenes | Correcto | Una orden repetida mantiene una sola recogida y una versión caducada se rechaza |
| Maqueta | Correcto | Diez IDs enlazados con sus señales y número nominal de anclajes |
| Pérdida de comunicación | Correcto | El conector conservó la lectura, marcó Q como falsa y bloqueó la comparación |
| Prueba HTTP desde el archivo exportado | Correcto | Se obtuvo una recomendación, se autorizó dos veces la misma orden y se completó el episodio. Resultado de 23 frente a 0 y furgoneta vacía |
| Histórico, soporte visual y métricas | Correcto | Respondieron /history, /metrics, /station.gltf, el panel y las diapositivas |
| Copia y restauración | Correcto | SQLite devolvió ok en las dos comprobaciones de integridad |
| Configuración de Compose | Correcto | docker compose config validó la configuración |
| Segundo equipo con contenedores | Correcto | GitHub Actions construyó las dos imágenes en Ubuntu, arrancó el sistema y completó la prueba HTTP con Docker Compose |

Los requisitos REQ-0001 a REQ-0023 cuentan con evidencia local por prueba, análisis o inspección. REQ-0024 se verificó en un segundo equipo con contenedores. El registro del 5 de diciembre conserva los pasos de construcción, despliegue, prueba y parada. [Ejecución en Ubuntu](https://github.com/daniellado01-lang/Proyecto_Gemelos_Digitales/actions/runs/47564592445)

## Verificación del 8 de diciembre de 2026

En Windows se ejecutó `python -m unittest -v` sobre la versión final de la demo. Pasaron las 12 pruebas en 5,48 segundos. Las dos incorporadas desde el ensayo del día 5 comprueban el historial y el seguimiento de bicicletas.

En la prueba del historial se intenta retirar una bici de una estación vacía, se devuelve una y se vuelve a intentar la recogida. Solo la devolución y la recogida que pudo completarse quedan registradas. Al reiniciar, el historial vuelve a estar vacío.

La prueba de seguimiento reproduce los 30 minutos del episodio y registra nueve recogidas. En el minuto 0 no hay bicis en circulación. En el minuto 3 aparecen la 334 y la 506. La prueba comprueba también que la bici 327 desaparece de la lista de bicis en circulación tras su devolución.

## Incidencias y criterios de aceptación

Una instancia de SQLite quedó abierta al terminar el primer ensayo de desconexión en Windows. El dato se había guardado, pero Windows impedía liberar el archivo de prueba. Se corrigió el cierre explícito de la conexión y volvió a pasar la suite completa.

El MAE de stock mejora en 0,006 bicicletas respecto a persistencia. El intervalo por días incluye cero. Se acepta el modelo para la comparación experimental de decisiones. Antes de usarlo para fijar turnos reales convendría repetir la evaluación con más meses y separar los festivos. El MAE de reconstrucción con los viajes ya conocidos es 0,2834 bicicletas.

## Mantenimiento

| Responsable propuesto | Cuándo | Comprobación y respuesta |
|---|---|---|
| Operador | Antes de cada sesión | Revisar hora, calidad y estación donante. Pausar ante datos antiguos |
| Mantenedor del software | Cada cambio de código | Ejecutar las pruebas y conservar el resultado junto al commit |
| Responsable de datos | Cuando se actualice el inventario o cambie la temporada | Regenerar el subconjunto, comprobar cobertura y reevaluar los dos modelos |
| Mantenedor del servicio | Semanal durante el uso | Crear copia del histórico. Una vez al mes, restaurarla en un directorio separado y revisar integridad |
