# Arranque y defensa

## Abrir el proyecto

Desde la carpeta del repositorio ejecuta **python server.py** y abre http://localhost:8765. Python 3.11 o posterior basta para ejecutar el proyecto y las pruebas. Los datos de la demo ya están en la carpeta data. En Windows puedes abrir **Iniciar.cmd**. Cierra la consola con Ctrl+C cuando acabes.

Con Docker Desktop en marcha, ejecuta **docker compose up --build -d** y abre la misma dirección. Para parar los servicios usa **docker compose down**. La primera construcción necesita acceso a la imagen base. El puerto del activo solo es accesible entre los contenedores. Si usas Python directamente se vincula a la interfaz local.

## Exposición de 15 minutos

| Tiempo | Qué enseñar y qué decir |
|---|---|
| 0–2 min | Plantea el problema. «El operador puede mover tres bicicletas. Quiero saber si esa decisión ayuda al conjunto de la zona o deja vacía la estación que las cede». |
| 2–4 min | Enseña en el mapa las diez estaciones. Distingue las mediciones de ocupación, los viajes históricos y las órdenes que ejecuta el simulador. |
| 4–6 min | Explica el corte de seis semanas y dos semanas. Enseña 0,659 frente a 0,665 y reconoce lo cerca que quedan modelo y persistencia. |
| 6–8 min | Reinicia y comprueba que el reloj indica las 18:00. Pulsa una estación. Enseña el identificador, las plazas y el vínculo entre el mapa y la maqueta. |
| 8–10 min | Compara tres bicicletas de Clay at Battery a Harry Bridges Plaza. Lee 10,93 frente a 20,43 y explica por qué conviene descartar ese traslado. |
| 10–12 min | Pulsa «Buscar el mejor traslado». Autoriza la propuesta de Ferry Building a Steuart at Market. Al reproducir, señala las tres bicicletas en tránsito. La entrega tarda tres minutos simulados. |
| 12–14 min | Al acabar se ven 23 minutos críticos sin traslado y 0 con la decisión. Si queda tiempo, reinicia y ejecuta la alternativa descartada. Da 56 en esa misma reproducción. |
| 14–15 min | Cierra con el alcance del lazo, el tiempo de furgoneta supuesto y el siguiente dato que pedirías al operador. |

Las diapositivas se abren en el navegador en /slides. Las flechas permiten avanzar y retroceder. La demo necesita el panel en otra pestaña.

Al autorizar el traslado se selecciona la estación receptora. Cada rectángulo corresponde a una plaza. Las bicicletas dibujadas indican ocupación, los rectángulos vacíos son plazas libres y el rayado identifica plazas fuera de servicio. El mapa de OpenStreetMap se incluye en el ZIP y funciona sin conexión. La línea naranja sigue las calles de la zona y la furgoneta avanza con el reloj del episodio. La duración sigue siendo la estimación del modelo. En «Actividad del episodio» aparecen las recogidas, las devoluciones y las entregas de la furgoneta. Los nombres son ficticios. Reiniciar borra esta lista y devuelve el inventario a las 18:00.

## Preguntas que pueden salir

**¿Cómo enseño el localizador de bicicletas?** Deja marcada «Ver bicicletas en movimiento» y pulsa la bici azul 443. A las 18:00 ya lleva un minuto de viaje desde Embarcadero at Vallejo. Su ficha muestra el destino y la llegada a las 18:15. Para enseñar un trayecto completo en clase, sigue la bici 327 desde Mechanics Plaza a las 18:19 hasta Temporary Transbay Terminal a las 18:21. Puedes pausar o avanzar un minuto cada vez. El archivo de viajes aporta el número de bicicleta, los dos extremos y los horarios. La línea y la posición entre ellos se estiman a partir de calles y accesos ciclistas de OpenStreetMap. El mapa solo sigue viajes identificados entre dos estaciones distintas de la zona. Una salida bloqueada por falta de stock no inicia el seguimiento.

**¿De dónde salen los 23 minutos?** Se suman por estación y por minuto. Dos estaciones bloqueadas a la vez durante cinco minutos suman diez. Los 23 pertenecen a la reproducción sin traslado.

**¿Por qué no dejar siempre el último valor?** Para predecir el stock a media hora es una referencia difícil de superar. La diferencia es pequeña y el intervalo de incertidumbre incluye cero. Para decidir un traslado necesitamos comparar cómo responde cada estación al mismo movimiento.

**¿Dónde se cierra el lazo?** La orden modifica el activo simulado y el cambio vuelve al gemelo por el conector. El sistema guarda el estado y lo representa en el panel. Las estaciones físicas aportaron los datos de referencia.

**¿Qué pasa si la furgoneta llega a una estación llena?** Conserva las bicicletas a bordo e intenta descargar en el siguiente minuto. Una furgoneta real necesitaría una política para desviarse o esperar.

## Comprobar y mantener

- Ejecuta **python -m unittest -v** para comprobar los componentes y el ciclo HTTP.
- Ejecuta **python validate.py** para recalcular los errores de flujo. Para el stock incluido, usa **python -c "from occupation import validate_stock; validate_stock()"**. **python evidence.py** recalcula el desglose por estación, el intervalo por días y los dos traslados.
- Para reconstruir el subconjunto desde los archivos originales, ejecuta **python prepare.py**, **python occupation.py**, **python validate.py** y **python evidence.py** por ese orden. **python geometry.py** regenera el glTF. Los extractores comprueban los archivos completos antes de usarlos.
- La API ofrece las últimas treinta lecturas en /history y las métricas en /metrics. En Compose, **docker compose stop activo** permite ensayar la pérdida de telemetría y **docker compose start activo** la recuperación. Al arrancar de nuevo, el activo comienza un episodio nuevo.
- Con el servidor local parado, **python backup.py copy copia.db** crea una copia consistente. **python backup.py restore copia.db** repone el histórico local. Para el volumen de Docker, ejecuta la copia dentro del servicio con **docker compose exec gemelo python backup.py copy /app/runtime/copia.db** y recupera el archivo con **docker compose cp gemelo:/app/runtime/copia.db ./copia.db**. Restaura con el servicio gemelo parado, usando un contenedor temporal con el mismo volumen.
