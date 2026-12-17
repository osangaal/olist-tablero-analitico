# Reporte de validación - esquema limpio

Base de datos: `olist.duckdb` · esquema: `limpio` (solo lectura, sin modificaciones)

Cada regla termina en APROBADA o FALLIDA, con la cifra que lo demuestra.

## Resultado de las 8 reglas

| Regla | Resultado | Cifra |
| --- | --- | --- |
| 1. limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite | ✅ APROBADA | 99,441 filas (crudo: 99,441); id_pedido repetidos: 0 |
| 2. limpio.items tiene las mismas filas que crudo.items | ✅ APROBADA | 112,650 filas (crudo: 112,650) |
| 3. La suma de precio y la suma de flete en limpio.items son iguales a las de crudo.items | ✅ APROBADA | precio limpio: 13,591,643.70 (crudo: 13,591,643.70); flete limpio: 2,256,599.44 (crudo: 2,256,599.44) |
| 4. La suma de total_pagado en limpio.pagos es igual a la suma de payment_value en crudo.pagos | ✅ APROBADA | total_pagado limpio: 16,008,872.12; payment_value crudo: 16,008,872.12 |
| 5. En limpio.resenas y en limpio.pagos, id_pedido no se repite | ✅ APROBADA | id_pedido repetidos en resenas: 0; en pagos: 0 |
| 6. Todas las calificaciones están entre 1 y 5, y no hay precios ni fletes negativos | ✅ APROBADA | calificaciones fuera de rango: 0; precios negativos: 0; fletes negativos: 0 |
| 7. Ningún pedido tiene fecha_entrega anterior a fecha_compra | ✅ APROBADA | pedidos con entrega anterior a compra: 0 |
| 8. Todo item encuentra su pedido en limpio.pedidos, su producto en limpio.productos y su vendedor en limpio.vendedores | ✅ APROBADA | items sin pedido: 0; sin producto: 0; sin vendedor: 0 |

## Resumen
- Reglas APROBADAS: 8/8
- Reglas FALLIDAS: 0/8

## Veredicto general
- Veredicto: **APROBADO**
