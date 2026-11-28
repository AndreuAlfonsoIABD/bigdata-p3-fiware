# Proyecto 3 · FIWARE

## Descripción y objetivo

Este repositorio corresponde al Proyecto 3 del módulo de Big Data.

El proyecto utiliza la plataforma FIWARE con sensores simulados y datos urbanos abiertos relacionados con el tráfico y la calidad del aire.

## Arquitectura

```mermaid id="f5j3c2"
flowchart TD
    A[Proyecto 3 · FIWARE]
    A --> B[Ingesta]
    A --> C[ETL]
    A --> D[Dashboard]
```

El diagrama muestra la estructura inicial del repositorio y sirve como referencia para organizar sus distintos componentes. Esta estructura podrá evolucionar a medida que se desarrolle el proyecto.

## Estructura del repositorio

```text id="v2k5n9"
bigdata-p3-fiware/
├── docker-compose.yml
├── ingesta/
├── etl/
├── simulacion/
│   └── simular_sensores.py
├── dashboard/
├── evidencias/
│   └── influxdb/
├── .gitignore
└── README.md
```

## Entorno de trabajo

El repositorio cuenta con una estructura inicial preparada para organizar los componentes del proyecto.

## Estado actual

- [x] Repositorio Git inicializado en la rama `main`.
- [x] Carpetas iniciales creadas.
- [x] Archivo `.gitignore` creado.
- [x] Archivo `README.md` creado.
- [ ] Desarrollo de los componentes del proyecto.

## Práctica · Bloque 2: InfluxDB y simulación de sensores

### Despliegue

`docker-compose.yml` levanta InfluxDB 3 Core en el puerto `8181` y conserva los datos en el volumen `influxdb-data`. La opción `--without-auth` simplifica la práctica local; no debe usarse en una instalación accesible desde una red o en producción.

```powershell
docker compose up -d influxdb
docker exec bigdata-influxdb influxdb3 create database smartcity
pip install influxdb3-python
python simulacion/simular_sensores.py
```

La base `smartcity` se crea una vez. El script es configurable mediante `INFLUX_HOST`, `INFLUX_DATABASE`, `INFLUX_TOKEN` y `SIMULACION_MINUTOS`; por defecto genera los últimos 60 minutos en UTC. Los nueve sensores producen 540 puntos (3 sensores por tipo × 60 minutos).

### Measurements, tags y fields

En InfluxDB 3 se habla también de tablas; aquí mantenemos el término *measurement* del modelo de la asignatura y de Line Protocol.

```mermaid
flowchart TD
    T[temperatura_humedad] --> T1[Tag: sensor_id]
    T --> T2[Fields: temperatura, humedad]
    C[co2] --> C1[Tag: sensor_id]
    C --> C2[Field: co2_ppm]
    A[calidad_agua] --> A1[Tag: sensor_id]
    A --> A2[Fields: ph, temperatura, cloro]
    T --> TS[Timestamp UTC: time]
    C --> TS
    A --> TS
```

| Measurement | Tags | Fields | Sensores simulados |
| ----------- | ---- | ------ | ----------------: |
| `temperatura_humedad` | `sensor_id` | `temperatura`, `humedad` | 3 |
| `co2` | `sensor_id` | `co2_ppm` | 3 |
| `calidad_agua` | `sensor_id` | `ph`, `temperatura`, `cloro` | 3 |

`sensor_id` tiene cardinalidad acotada y estable, y se usa para seleccionar una serie. Las mediciones numéricas cambian en cada lectura, por lo que son fields: convertirlas en tags crearía series nuevas continuamente. Cada tipo de sensor tiene su tabla para no mezclar magnitudes y unidades diferentes; las medidas que llegan juntas de un sensor de agua sí comparten una tabla.

### Consultas SQL

Q1 obtiene las lecturas recientes de un sensor. Mantén un rango temporal para acotar el escaneo:

```sql
SELECT time, temperatura, humedad
FROM temperatura_humedad
WHERE sensor_id = 'temp-003'
  AND time >= now() - INTERVAL '1 hour'
ORDER BY time DESC
LIMIT 5;
```

Q2 agrupa la temperatura en ventanas de diez minutos:

```sql
SELECT date_bin(INTERVAL '10 minutes', time) AS ventana,
       AVG(temperatura) AS temp_media
FROM temperatura_humedad
WHERE sensor_id = 'temp-003'
  AND time >= now() - INTERVAL '1 hour'
GROUP BY ventana
ORDER BY ventana;
```

Q3 devuelve una lectura reciente por sensor. El enunciado propone `DISTINCT ON`, pero la alternativa portable en InfluxDB 3/DataFusion es numerar las filas de cada sensor y quedarse con la primera:

```sql
SELECT sensor_id, time, temperatura, humedad
FROM (
  SELECT sensor_id, time, temperatura, humedad,
         row_number() OVER (
           PARTITION BY sensor_id ORDER BY time DESC
         ) AS rn
  FROM temperatura_humedad
  WHERE time >= now() - INTERVAL '1 hour'
)
WHERE rn = 1
ORDER BY sensor_id;
```

Las consultas se pueden ejecutar con `docker exec -it bigdata-influxdb influxdb3 query --database smartcity "<SQL>"`. El uso de `row_number()` sigue la sintaxis de funciones de ventana que admite InfluxDB 3 Core ([documentación oficial](https://docs.influxdata.com/influxdb3/core/reference/sql/functions/window/)).

### Verificación de la ejecución

Se ejecutó el simulador dos veces: hay 360 puntos acumulados por tabla (180 por ejecución) y tres sensores por measurement:

| Measurement | Puntos | Sensores |
| ----------- | -----: | -------: |
| `temperatura_humedad` | 360 | 3 |
| `co2` | 360 | 3 |
| `calidad_agua` | 360 | 3 |

Las capturas siguientes corresponden a la ejecución del 28/11/2026. Q1 devuelve cinco lecturas; Q2 agrupa la hora reciente en ventanas de diez minutos; Q3 devuelve una fila por sensor:

| sensor_id | time (UTC) | temperatura | humedad |
| --------- | ---------- | ----------: | ------: |
| `temp-001` | 2026-11-28 12:19:56.642970 | 29,1 | 56,8 |
| `temp-002` | 2026-11-28 12:19:56.642970 | 31,9 | 39,4 |
| `temp-003` | 2026-11-28 12:19:56.642970 | 23,2 | 62,8 |

#### Evidencias de las consultas

![Q1: últimas lecturas de temp-003](evidencias/influxdb/01_q1_ultimas_lecturas.png)

![Q2: medias por ventanas de diez minutos](evidencias/influxdb/02_q2_media_por_ventanas.png)

![Q3: última lectura por sensor](evidencias/influxdb/03_q3_ultima_por_sensor.png)

El valor de las mediciones es aleatorio; al volver a ejecutar el script cambiarán los valores y los timestamps. La [ficha visual complementaria con el SQL y los resultados](evidencias/influxdb/consultas_sql.html) se conserva como referencia adicional.
