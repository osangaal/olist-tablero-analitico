# Resumen del modelo estrella

Base de datos: `olist.duckdb` · esquema: `estrella` (solo lectura de `limpio`)

## a) Filas de cada tabla del esquema estrella

| Tabla | Filas |
| --- | --- |
| `dim_cliente` | 99,441 |
| `dim_producto` | 32,951 |
| `dim_vendedor` | 3,095 |
| `dim_fecha` | 774 |
| `dim_pedido` | 99,441 |
| `hechos_ventas` | 112,650 |

## b) Consistencia con limpio.items

- Filas en limpio.items: 112,650
- Filas en estrella.hechos_ventas: 112,650
- Suma de precio en limpio.items: 13,591,643.70
- Suma de precio en estrella.hechos_ventas: 13,591,643.70
- Filas coinciden: SÍ
- Suma de precio coincide: SÍ

## c) Filas huérfanas en hechos_ventas

| Dimensión | Filas huérfanas |
| --- | --- |
| cliente | 0 |
| producto | 0 |
| vendedor | 0 |
| fecha | 0 |
| pedido | 0 |

## Veredicto
- Modelo estrella consistente: SÍ
