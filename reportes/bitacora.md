# Bitácora de limpieza - esquema limpio

Base de datos: `olist.duckdb` · esquema origen: `crudo` · esquema destino: `limpio`
El esquema crudo no se modifica. No se borran filas de pedidos ni de items.

- **pedidos / varias:** Renombrar columnas a español y convertir fechas a TIMESTAMP. Nombres en español y tipos de dato correctos. Filas afectadas: 99,441.
- **items / varias:** Renombrar columnas a español y convertir tipos. Nombres en español, número de ítem a entero, precio y flete a DECIMAL(12,2). Filas afectadas: 112,650.
- **pagos / varias:** Renombrar columnas a español y convertir tipos. Nombres en español, tipos enteros y DECIMAL(12,2). Filas afectadas: 103,886.
- **resenas / varias:** Renombrar columnas a español y convertir tipos. Nombres en español, calificación a entero, fechas a TIMESTAMP. Filas afectadas: 99,224.
- **clientes / varias:** Renombrar columnas a español y limpiar ciudad/estado. Ciudad en minúscula sin espacios sobrantes, estado en mayúscula. Filas afectadas: 99,441.
- **vendedores / varias:** Renombrar columnas a español y limpiar ciudad/estado. Ciudad en minúscula sin espacios sobrantes; si tiene barra/coma/barra invertida, se conserva texto antes del signo. Estado en mayúscula. Filas afectadas: 3,095.
- **productos / categoria:** Reemplazar categoría vacía/nula por 'sin_categoria'. Productos sin categoría quedan como 'sin_categoria'. Filas afectadas: 610.
- **productos / categoria_ingles:** Agregar columna con traducción del inglés. Se toma de tabla traduccion; si no hay traducción, se conserva el nombre original. Filas afectadas: 32,951.
- **resenas / varias:** Una sola fila por pedido (fecha_respuesta más reciente). Pedidos con varias reseñas se reducen a la más reciente; columnas: id_pedido, calificacion, fecha_respuesta. Filas afectadas: 547.
- **pagos / varias:** Una sola fila por pedido con agregación. total_pagado (suma), n_pagos (cantidad) y tipo_pago_principal (tipo del pago de mayor valor). Filas afectadas: 99,440.
- **pedidos / fecha_inconsistente:** Agregar columna booleana para marcar fechas inconsistentes. Verdadero cuando despacho es anterior a compra o entrega es anterior a despacho; se marcan, no se borran. Filas afectadas: 189.
- **traduccion / varias:** Copiar tabla de traducción al esquema limpio. Sin cambios; referencia para categoria_ingles. Filas afectadas: 71.