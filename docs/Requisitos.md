# Matriz de requisitos y verificación

Las capacidades C1 a C5 están definidas en el CONOPS del documento de diseño. Cada fila enlaza la necesidad del operador con el componente que la resuelve y con una comprobación repetible. Las cifras de validación corresponden al subconjunto incluido en esta versión.

| ID | Origen | Requisito | Prioridad | Componente | Método y evidencia | Entorno |
|---|---|---|---|---|---|---|
| REQ-0001 | C1 | La zona contendrá diez estaciones con ID único. | Imprescindible | prepare.py | Test · test_inventory | Laboratorio local |
| REQ-0002 | C1 | Cada estación tendrá capacidad nominal positiva. | Imprescindible | prepare.py | Test · test_inventory | Laboratorio local |
| REQ-0003 | C1 | La maqueta glTF vinculará cada estación a su ID de datos. | Imprescindible | geometry.py | Test · test_gltf_links | Laboratorio local |
| REQ-0004 | C1 | El número de anclajes dibujados coincidirá con la capacidad nominal. | Deseable | geometry.py | Test · test_gltf_links | Laboratorio local |
| REQ-0005 | C1 | El operador podrá inspeccionar el stock por estación y la fecha con huso horario. | Imprescindible | server.py | GET /state y lectura del panel | Laboratorio local |
| REQ-0006 | C1 | El conector conservará la última instantánea al desconectarse el activo. | Imprescindible | server.py | Test · test_cycle_and_outage | Laboratorio local |
| REQ-0007 | C1 | El gemelo bloqueará nuevas comparaciones mientras Q sea falsa. | Imprescindible | server.py | Test · test_cycle_and_outage | Laboratorio local |
| REQ-0008 | C2 | La calibración utilizará 42 días anteriores al comienzo de la prueba. | Imprescindible | model.py | Test · test_training_partition | Laboratorio local |
| REQ-0009 | C2 | Se medirán salidas y llegadas en 6.710 ventanas de estación. | Imprescindible | validate.py | Test · test_real_validation | Laboratorio local |
| REQ-0010 | C2 | El horizonte de predicción será de 30 minutos. | Imprescindible | validate.py | Análisis · data/validation.json | Laboratorio local |
| REQ-0011 | C2 | El stock se comparará con persistencia y con la media histórica de la franja. | Imprescindible | occupation.py | Análisis · data/stock_validation.json | Laboratorio local |
| REQ-0012 | C2 | El ensayo de stock conservará solo pares medidos a 30 minutos de distancia. | Imprescindible | occupation.py | Análisis · 6.510 pares, resultado en stock_validation.json | Laboratorio local |
| REQ-0013 | C3 | Dos alternativas se evaluarán con las mismas secuencias de eventos. | Imprescindible | model.py | Test · test_same_scenarios | Laboratorio local |
| REQ-0014 | C3 | La comparación informará del ahorro medio, P10, P90 y frecuencia de empeoramiento. | Deseable | model.py | Análisis · data/evidence.json, dos decisiones | Laboratorio local |
| REQ-0015 | C3 | La recomendación incluirá la opción de mantener el reparto con beneficio cero. | Imprescindible | server.py | Inspección de /recommend y verify_deployment.py | Laboratorio local |
| REQ-0016 | C3 | El marcador acumulará como máximo diez minutos de estación por minuto de reloj. | Imprescindible | asset.py | Test · test_replay y regla de recuento en step | Laboratorio local |
| REQ-0017 | C4 | La carga retirada se conservará en la furgoneta durante el recorrido. | Imprescindible | asset.py | Test · test_limits_and_transit | Laboratorio local |
| REQ-0018 | C4 | La carga que encuentre la estación llena permanecerá en tránsito. | Imprescindible | model.py | Test · test_no_room_at_arrival | Laboratorio local |
| REQ-0019 | C4 | Dos peticiones con la misma clave producirán una sola recogida. | Imprescindible | asset.py | Test · test_version_and_idempotence | Laboratorio local |
| REQ-0020 | C4 | El activo rechazará una orden incompatible con la revisión de inventario. | Imprescindible | asset.py | Test · test_version_and_idempotence | Laboratorio local |
| REQ-0021 | C4 | El episodio terminará tras treinta pasos aunque se soliciten pasos adicionales. | Imprescindible | asset.py | Test · test_replay | Laboratorio local |
| REQ-0022 | C5 | La API permitirá consultar hasta treinta lecturas archivadas. | Imprescindible | server.py | Test · test_cycle_and_outage y consulta con LIMIT 30 | Laboratorio local |
| REQ-0023 | C5 | Una ejecución desde copia limpia deberá reproducir el resultado 23 frente a 0. | Imprescindible | verify_deployment.py | Prueba HTTP de aceptación | Laboratorio local |
| REQ-0024 | C5 | El sistema levantará ambos servicios en un segundo equipo con Docker Compose. | Imprescindible | compose.yaml | Arranque independiente y verify_deployment.py | Segundo equipo |

Los resultados de ejecución y las comprobaciones pendientes se recogen en [el informe de pruebas](Pruebas.md).
