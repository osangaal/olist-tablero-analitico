# Publicación en Supabase

Fecha de publicación: 2026-12-09 20:21:06

Base de datos destino: Supabase (esquema `estrella`, conexión con sslmode=require)

## Comparativa de filas por tabla

| Tabla | Filas en DuckDB | Filas en Supabase | Coincide |
| --- | --- | --- | --- |
| `dim_cliente` | 99,441 | 99,441 | SÍ |
| `dim_producto` | 32,951 | 32,951 | SÍ |
| `dim_vendedor` | 3,095 | 3,095 | SÍ |
| `dim_fecha` | 774 | 774 | SÍ |
| `dim_pedido` | 99,441 | 99,441 | SÍ |
| `hechos_ventas` | 112,650 | 112,650 | SÍ |

## Comparativa de suma de precio (hechos_ventas)

- Suma de precio en DuckDB: 13,591,643.70
- Suma de precio en Supabase: 13,591,643.70
- Coincide: SÍ

## Veredicto

Publicación exitosa: todas las tablas y la suma de precio coinciden entre DuckDB y Supabase.