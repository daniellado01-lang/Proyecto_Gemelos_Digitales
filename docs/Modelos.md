# Qué predice el modelo y cómo se ha comprobado

## MOD-001 v1.0 · Flujo por estación

Una estación con una bicicleta a las seis de la tarde puede aguantar media hora o vaciarse en pocos minutos. Para estimar lo que ocurrirá se recuperan los días anteriores del mismo tipo y las salidas y llegadas de esa misma franja. Un día laborable dispone de 30 ejemplos de entrenamiento y un fin de semana, de 12, salvo al cruzar el corte temporal. Se conserva toda la zona de cada día. Esto mantiene las coincidencias que se perderían al sortear diez estaciones de forma independiente.

Para estimar la demanda de cada estación utilicé los viajes registrados en días comparables. Recibe la hora, el tipo de día y el identificador de estación. Devuelve llegadas y salidas por media hora. Si se conoce el stock, se suma el saldo previsto y se limita el resultado entre cero y la capacidad efectiva. Probé el modelo en las diez estaciones de la zona, con datos de invierno y predicciones a treinta minutos. Los datos no distinguen festivos del resto de días laborables.

Para calibrar el modelo utilicé los datos del 4 de enero al 14 de febrero de 2016, ambos incluidos. Reservé las dos semanas siguientes para comprobar las predicciones. Los instantes se toman cada media hora. Se excluye la última ventana si su extremo queda fuera del periodo. Los intervalos sin viaje cuentan también. La unidad de evaluación es una estación en una ventana de treinta minutos.

**Tabla 1. Error absoluto medio en bicicletas. Elaboración propia a partir de los registros del sistema.**

| Magnitud | Modelo | Referencia 1 | Referencia 2 | Casos |
|---|---:|---:|---:|---:|
| Salidas | 0,3937 | 0,4799 (última media hora) | 0,4346 (cero) | 6.710 |
| Llegadas | 0,3850 | 0,4952 (última media hora) | 0,4566 (cero) | 6.710 |
| Stock al terminar | 0,6594 | 0,6654 (persistencia) | 2,6919 (media de la franja) | 6.510 |

Para el stock se necesitan dos lecturas reales separadas por treinta minutos. De las 2.688 lecturas posibles por estación, pude recuperar 2.678 (99,63 %). Si faltaba una de las dos lecturas de un par, lo dejé fuera del cálculo. El error de stock va de 0,4585 bicis en Embarcadero at Vallejo a 1,2683 en Ferry Building. El promedio oculta esa diferencia.

La ventaja media sobre persistencia es de 0,006 bicicletas. Al remuestrear días completos mil veces con semilla fija, el intervalo percentil del 95 % para esa ventaja va de −0,0310 a 0,0422. Con solo dos semanas de prueba no hay base para asegurar una mejora estable sobre persistencia. El resultado más claro está en las llegadas y salidas.

## MOD-002 v1.0 · Simulación de la zona

Para comparar traslados, modelé la zona completa con una simulación por eventos discretos. Recibe la capacidad efectiva, el stock observado, los viajes del escenario, la estación donante, la receptora y la cantidad. Simula recogida, tránsito y descarga. Una bicicleta que sigue en la furgoneta no cuenta como disponible. Supuse que la furgoneta ya estaba en la estación de origen al autorizar la recogida. Fijé una velocidad de 12 km/h y reservé dos minutos para manipular las bicis. El histórico no incluye tiempos reales de furgoneta con los que ajustar esos valores.

La comprobación retrospectiva reconstruye el stock final con los viajes ya conocidos y lo contrasta con mediciones independientes de ocupación. El MAE es de **0,2834 bicicletas** por estación y media hora. Este ensayo comprueba la dinámica del inventario y es distinto de pronosticar viajes desconocidos. Parte del desacuerdo puede deberse a redistribuciones del operador, plazas fuera de servicio o diferencias de muestreo. El histórico no permite asignar cada discrepancia a una causa.

El servicio prueba la inacción y los pares factibles para la cantidad solicitada. Para cada par calcula por separado los minutos críticos de la donante y la receptora. Informa de la media, los percentiles empíricos 10 y 90 y la fracción de días en que empeora. Cuando ninguna acción mejora el resultado esperado, recomienda mantener el reparto.

**Tabla 2. Ejemplo de decisión con tres bicicletas, el 17 de febrero de 2016 a las 18:00. Elaboración propia.**

| Alternativa | Minutos críticos esperados | Minutos críticos al reproducir los viajes de ese día |
|---|---:|---:|
| Mantener las bicicletas | 10,93 | 23 |
| Ferry Building a Steuart at Market | 3,53 | 0 |
| Clay at Battery a Ferry Building | 20,43 | 56 |

La primera orden ahorra 7,40 minutos en la media de los 30 escenarios. El intervalo empírico de ahorro es de 0 a 15 minutos. La segunda pierde 9,50 minutos de media y empeora el reparto en 20 de los 30 escenarios. Después de calcular los resultados globales, elegí este episodio para enseñar cómo un traslado puede aliviar el problema y otro puede agravarlo. La columna de reproducción incluye intervenciones hipotéticas. La red de San Francisco no recibió esas órdenes.

**Revalidación.** Una ampliación de la zona, un cambio de capacidad, otro horizonte o datos de otra temporada exigen repetir las dos evaluaciones. Antes de usar el sistema para asignar una furgoneta real habría que medir el tiempo hasta la donante y los recorridos por carretera. El modelo tampoco estima el número de usuarios que abandonaron el viaje por falta de bicicletas.
