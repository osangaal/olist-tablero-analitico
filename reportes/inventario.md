# Inventario de calidad - esquema crudo

Base de datos: `olist.duckdb` · esquema: `crudo`
Todas las columnas cargadas como texto (`all_varchar`).

## a) Tablas crudas: filas y columnas

| Tabla | Archivo | Filas | Columnas |
| --- | --- | --- | --- |
| `pedidos` | `olist_orders_dataset.csv` | 99,441 | 8 |
| `items` | `olist_order_items_dataset.csv` | 112,650 | 7 |
| `pagos` | `olist_order_payments_dataset.csv` | 103,886 | 5 |
| `resenas` | `olist_order_reviews_dataset.csv` | 99,224 | 7 |
| `clientes` | `olist_customers_dataset.csv` | 99,441 | 5 |
| `productos` | `olist_products_dataset.csv` | 32,951 | 9 |
| `vendedores` | `olist_sellers_dataset.csv` | 3,095 | 4 |
| `traduccion` | `product_category_name_translation.csv` | 71 | 2 |

## b) Hallazgos (cifras exactas)

- **Productos sin categoría:** 610
- **Valores de review_id repetidos en resenas:** 789
- **Pedidos con más de una reseña:** 547
- **Pedidos sin ningún producto en items:** 775
- **Pedidos sin ningún pago:** 1
- **Categorías de producto que no aparecen en traduccion:** 2
- **Pedidos con fecha de despacho anterior a la compra, o entrega anterior al despacho:** 189
- **Ejemplos de ciudades de vendedores mal escritas (con barra, coma o números):**
  - `4482255`
  - `auriflama/sp`
  - `barbacena/ minas gerais`
  - `carapicuiba / sao paulo`
  - `cariacica / es`
  - `jacarei / sao paulo`
  - `maua/sao paulo`
  - `mogi das cruzes / sp`
  - `novo hamburgo, rio grande do sul, brasil`
  - `pinhais/pr`
- **Clientes únicos (customer_unique_id):** 96,096
- **customer_id distintos:** 99,441
