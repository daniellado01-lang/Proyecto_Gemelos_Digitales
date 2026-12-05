# Gemelo digital de una zona de bicicletas compartidas

¿Compensa mover tres bicicletas antes de la hora punta? El proyecto estudia diez estaciones de San Francisco. El operador puede comparar el mismo periodo con y sin traslado y comprobar qué ocurre en la estación donante.

## Alcance

En Windows, abre **Iniciar.cmd**. Desde una terminal puedes ejecutar **python server.py** y abrir http://localhost:8765. El conjunto de datos está incluido. La [guía de arranque y defensa](docs/Operacion.md) explica también el despliegue con Docker.

- [Diseño y concepto de operación](docs/Diseno.md)
- [Memoria técnica en PDF](docs/Memoria_tecnica.pdf)
- [Diapositivas en PDF](docs/Presentacion.pdf)
- [Requisitos y trazabilidad](docs/Requisitos.md)
- [Modelos y validación temporal](docs/Modelos.md)
- [Resultados de las pruebas](docs/Pruebas.md)
- [Presentación para la defensa](web/slides.html), disponible en http://localhost:8765/slides durante la demo

Un operador, una furgoneta y un horizonte de treinta minutos. La intervención se ejecuta sobre el activo simulado. Los históricos permiten contrastar las predicciones con mediciones de estaciones reales.

## Fuente

Bay Area Bike Share, septiembre de 2015 a agosto de 2016. El archivo publicado junto al estudio de reequilibrado contiene estaciones, ocupación y viajes del mismo periodo. Este año complementa el histórico de 2013–2015 considerado inicialmente.

[Datos del tercer año](https://github.com/TwinkleBill/babs_open_data_year_3) · [Estudio que identifica la fuente](https://doi.org/10.3390/en12132578)
