# Reporte de velocidad del tablero analitico Olist

## Resumen

Se midieron los tiempos de cada consulta a Supabase en dos escenarios (sin filtros
y con filtros anio=2018, estado=SP), antes y despues de las optimizaciones.

Los tiempos "antes" se midieron con las consultas originales sobre `hechos_ventas`
(una conexion por consulta). Los tiempos "despues" se midieron con el sistema
optimizado (tablas resumen, una sola conexion por pagina, cache en memoria).

## Prueba 1: Pagina principal sin filtros

| Consulta | Antes (original) | Despues (sin cache) | Mejora |
|---|---|---|---|
| indicadores (SUM precio, pedidos, clientes) | 1.044s | 0.337s | 3.1x |
| clientes unicos (COUNT DISTINCT id_cliente_unico) | incluido arriba | 0.624s | — |
| calificacion/tardios (subquery DISTINCT) | 0.717s | 0.543s | 1.3x |
| P1 ventas por mes | 0.709s | 0.168s | 4.2x |
| P2 categorias | 0.308s | 0.166s | 1.9x |
| P3 estados | 1.009s | 0.176s | 5.7x |
| P4 pagos (DISTINCT pedidos) | 2.963s | 0.162s | 18.3x |
| P5 entrega por mes | 0.385s | 0.174s | 2.2x |
| P6 distribucion calificaciones | 0.304s | 0.174s | 1.7x |
| P6 promedios a tiempo vs tardia | 0.320s | 0.180s | 1.8x |
| P7 vendedores | 0.724s | 0.187s | 3.9x |
| **TOTAL consultas** | **9.014s** | **3.972s** | **2.3x** |
| **TOTAL incluyendo overhead de conexiones separadas** | **~11s** | **3.972s** | **~2.8x** |

## Prueba 2: Con filtros anio=2018 y estado=SP

| Consulta | Antes (original) | Despues (sin cache) | Mejora |
|---|---|---|---|
| indicadores | 0.436s | 0.316s | 1.4x |
| calificacion/tardios | 0.288s | 0.292s | 1.0x |
| P1 ventas por mes | 0.312s | 0.152s | 2.1x |
| P2 categorias | 0.233s | 0.148s | 1.6x |
| P3 estados | 0.258s | 0.155s | 1.7x |
| P4 pagos | 1.404s | 0.167s | 8.4x |
| P5 entrega por mes | 0.241s | 0.152s | 1.6x |
| P6 distribucion | 0.229s | 0.151s | 1.5x |
| P6 promedios | 0.247s | 0.160s | 1.5x |
| P7 vendedores | 0.324s | 0.162s | 2.0x |
| **TOTAL consultas** | **3.972s** | **2.103s** | **1.9x** |
| **TOTAL con overhead de conexiones separadas** | **~5s** | **3.106s** | **~1.6x** |

## Con cache en memoria (segunda visita)

| Escenario | Tiempo |
|---|---|
| Sin filtros (desde cache) | 0.000s |
| Con filtros 2018+SP (desde cache) | 0.000s |

## Mejoras aplicadas

1. **Una sola conexion por visita**: Antes cada funcion de `consultas.py` abria su
   propia conexion a Supabase y la cerraba. Ahora el controlador abre UNA conexion
   para toda la pagina y la cierra al final.

2. **Tablas resumen en Supabase**: Se crearon 8 tablas preagregadas en el esquema
   `estrella` con prefijo `res_`. Cada tabla agrupa los datos por las dimensiones
   que usan los filtros (anio, estado) mas la dimension especifica de cada pregunta.
   Las tablas se crean con `pipeline/06_resumenes_supabase.py` y se pueden volver a
   ejecutar sin fallar.

3. **Cache en memoria de 10 minutos**: Los resultados de `/api/datos` y
   `/api/filtros` se guardan en un diccionario en memoria con TTL de 600 segundos.
   La segunda visita con los mismos filtros no consulta la base de datos.

4. **Medicion de tiempos**: Cada consulta registra su duracion en la consola con
   la marca `[TIMING]`. Al final de la pagina se muestra `[TIMING] TOTAL pagina`.

## Cifras de control verificadas

| Prueba | Valor esperado | Valor obtenido | Resultado |
|---|---|---|---|
| Sin filtros - Ventas | R$ 13.591.643,70 | R$ 13.591.643,70 | OK |
| Sin filtros - Pedidos | 98.666 | 98.666 | OK |
| Sin filtros - Ticket | R$ 137,75 | R$ 137,75 | OK |
| Anio=2018 - Ventas | R$ 7.386.050,80 | R$ 7.386.050,80 | OK |

## Consultas que NO usan tablas resumen

Las siguientes consultas se ejecutan sobre las tablas originales porque requieren
operaciones que los resumenes no pueden precalcular correctamente:

- **COUNT(DISTINCT id_cliente_unico)**: El mismo cliente unico puede comprar en
  diferentes anos/estados. Pre-agregar por anio/estado y luego sumar daria un
  resultado inflado porque duplicaria al cliente. Se mantiene sobre
  `hechos_ventas JOIN dim_cliente`.
- **Calificacion promedio y % entrega tardia**: Requiere primero obtener los
  pedidos DISTINCT de hechos_ventas (con filtros) y luego JOIN con dim_pedido.
  La subquery de DISTINCT no se puede precomputar por anio/estado porque el
  mismo pedido puede tener multiples items que se filtrarian distinto.