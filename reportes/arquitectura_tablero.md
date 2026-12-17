# Arquitectura del Tablero Analítico Olist

## 1. Estructura de carpetas y archivos (todo dentro de `tablero/`)

```
tablero/
├── iniciar_local.py              # Inicia la app en http://localhost:5000 (modo local)
├── requirements.txt              # flask, psycopg2-binary, python-dotenv (solo para Vercel)
├── vercel.json                   # Configuración de despliegue en Vercel
├── api/
│   └── index.py                  # Punto de entrada Vercel: importa create_app y expone `app`
└── app/
    ├── __init__.py               # Función create_app(): instancia Flask, registra blueprints
    ├── models/
    │   ├── __init__.py
    │   ├── db.py                 # Conexión a Supabase (psycopg2, sslmode=require, una por petición)
    │   └── consultas.py          # Una función por pregunta de negocio (7 funciones + indicadores)
    ├── controllers/
    │   ├── __init__.py
    │   └── main.py               # Rutas Flask: GET /, GET /api/filtros, GET /api/datos, GET /salud
    ├── views/
    │   └── templates/
    │       ├── __init__.py
    │       └── index.html        # Página única del tablero (SPA con filtros y 7 secciones)
    └── static/
        ├── __init__.py
        ├── css/
        │   └── style.css         # Estilos profesionales y sobrios en español
        └── js/
            └── app.js            # Lógica frontend: llama a /api/filtros y /api/datos, dibuja gráficos
```

## 2. Responsabilidad de cada archivo

| Archivo | Capa | Responsabilidad |
|---|---|---|
| `tablero/iniciar_local.py` | Entrada local | Carga `.env`, importa `create_app` de `app`, arranca Flask en `localhost:5000` |
| `tablero/requirements.txt` | Dependencias | Lista `flask`, `psycopg2-binary`, `python-dotenv` (sin `duckdb` ni `pandas`) |
| `tablero/vercel.json` | Despliegue | Configura Vercel para usar `api/index.py` como punto de entrada |
| `tablero/api/index.py` | Entrada Vercel | Importa `create_app` desde `app`, instancia la aplicación y expone la variable `app` |
| `tablero/app/__init__.py` | App | Función `create_app()`: crea la Flask app, lee `DATABASE_URL`, registra el blueprint de `controllers.main` |
| `tablero/app/models/db.py` | Modelo | Abre una conexión a Supabase con `psycopg2` y `sslmode=require` por petición; la cierra al terminar. Solo lectura (`SELECT`). |
| `tablero/app/models/consultas.py` | Modelo | Contiene una función por pregunta de negocio (7 funciones) más una función de indicadores globales. Cada función recibe filtros (anio, estado) y devuelve diccionarios/listas listas para JSON. |
| `tablero/app/controllers/main.py` | Controlador | Blueprint Flask con las 4 rutas. Orquesta llamadas a `consultas.py` y `db.py`, serializa a JSON y renderiza `index.html`. |
| `tablero/app/views/templates/index.html` | Vista | Página única del tablero con filtros (año, estado), 7 secciones de indicadores/gráficos y contenedores para datos JSON. |
| `tablero/app/static/css/style.css` | Vista | Estilos visuales: colores para estados, diseño sobrio en español, responsivo para portátil. |
| `tablero/app/static/js/app.js` | Vista | Llama a `/api/filtros` y `/api/datos` con `fetch`, pinta los 7 gráficos (Chart.js o similar) y actualiza indicadores sin recargar la página. |

## 3. Rutas de Flask

| Ruta | Método | Parámetros | Datos entregados a la vista |
|---|---|---|---|
| `GET /` | GET | Ninguno | Renderiza `index.html` con los filtros iniciales (años y estados disponibles). |
| `GET /api/filtros` | GET | Ninguno | JSON con `anios` (lista de años disponibles) y `estados` (lista de estados de clientes disponibles). |
| `GET /api/datos` | GET | `anio` (opcional), `estado` (opcional) | JSON completo con indicadores y las 7 respuestas de negocio (ver contrato abajo). |
| `GET /salud` | GET | Ninguno | JSON con `estado` ("ok" o "error") y mensaje si la conexión a Supabase funciona, sin mostrar `DATABASE_URL`. |

## 4. Contrato del JSON de `GET /api/datos`

La respuesta es un único objeto JSON con las siguientes llaves:

| Llave | Tipo | Descripción | Ejemplo |
|---|---|---|---|
| `indicadores` | objeto | KPIs globales | `{"ventas": 13591643.70, "flete": 2256599.44, "pedidos": 98666, "ticket_promedio": 137.76, "clientes": 96096, "calificacion_promedio": 4.12, "porcentaje_entrega_tardia": 5.9}` |
| `ventas_por_mes` | array de objetos | Evolución mensual de ventas (mes, ventas, pedidos) | `[{"mes": "2017-01", "ventas": 500000.00, "pedidos": 3500}, ...]` |
| `categorias` | array de objetos | Top 10 categorías por ventas con Pareto acumulado | `[{"categoria": "health_beauty", "ventas": 1258681.34, "porcentaje": 9.3, "porcentaje_acumulado": 9.3}, ...]` |
| `estados` | array de objetos | Top 10 estados de clientes con cantidad | `[{"estado": "SP", "clientes": 35000, "pedidos": 42000}, ...]` |
| `pagos` | array de objetos | Tipo de pago y porcentaje de pedidos | `[{"tipo": "credit_card", "porcentaje_pedidos": 74.0}, ...]` |
| `entrega_por_mes` | array de objetos | Días promedio de entrega y % tardío por mes | `[{"mes": "2017-01", "dias_promedio": 12.1, "porcentaje_tardio": 5.2}, ...]` |
| `satisfaccion` | objeto | Distribución de calificaciones 1-5 y promedio a tiempo vs tardía | `{"distribucion": {"1": 11424, "2": 3151, "3": 8179, "4": 19142, "5": 57328}, "promedio_a_tiempo": 4.29, "promedio_tardia": 2.57}` |
| `vendedores` | array de objetos | Top 10 vendedores con ciudad, estado, ventas y pedidos | `[{"id_vendedor": "abc123", "ciudad": "sao paulo", "estado": "SP", "ventas": 50000.00, "pedidos": 300}, ...]` |

**Notas del contrato:**
- Los números monetarios se entregan como `float` (dos decimales). El formato con punto para miles y coma para decimales se aplica en el frontend (JavaScript).
- `porcentaje_acumulado` en categorías es para el gráfico de Pareto (línea de acumulado hasta el 80%).
- Los arrays `categorias`, `estados` y `vendedores` están ordenados de mayor a menor por ventas/cantidad.

## 5. Tablas y columnas del esquema estrella usadas por cada pregunta

| Pregunta | Tabla(s) del esquema estrella | Columnas usadas |
|---|---|---|
| P1. Ventas y evolución mensual | `hechos_ventas`, `dim_fecha` | `precio`, `fecha_compra`, `anio`, `mes` |
| P2. Categorías (Pareto) | `hechos_ventas`, `dim_producto` | `precio`, `id_producto`, `categoria` |
| P3. Estados de clientes | `hechos_ventas`, `dim_cliente` | `id_cliente`, `estado` |
| P4. Formas de pago | `hechos_ventas`, `dim_pedido` | `id_pedido`, `tipo_pago_principal` (agrupado por pedido distinto) |
| P5. Entrega a tiempo | `hechos_ventas`, `dim_pedido` | `id_pedido`, `entrega_tardia`, `dias_entrega` (solo pedidos con `dias_entrega` no nulo) |
| P6. Satisfacción y entrega tardía | `hechos_ventas`, `dim_pedido` | `id_pedido`, `calificacion`, `entrega_tardia` (promedio a tiempo vs tardía) |
| P7. Vendedores top | `hechos_ventas`, `dim_vendedor` | `precio`, `id_vendedor`, `ciudad`, `estado` |

**Regla de unicidad de pedidos (P4, P5, P6):** Primero se obtienen los `id_pedido` distintos de `hechos_ventas` aplicando los filtros de año y estado, luego se hace `JOIN` con `dim_pedido` sobre `id_pedido`. Nunca se cuenta un pedido dos veces aunque tenga varios productos.

## 6. Funcionamiento en local y en Vercel

**En local:**
1. El usuario ejecuta `uv run tablero/iniciar_local.py` desde la raíz del proyecto.
2. `iniciar_local.py` lee `DATABASE_URL` de `.env` (en la raíz del proyecto) con `python-dotenv`.
3. Importa `create_app` desde `tablero.app`, crea la aplicación Flask y la arranca en `http://localhost:5000`.
4. Cada petición abre una conexión a Supabase con `sslmode=require` y la cierra al terminar.

**En Vercel:**
1. Se despliega solo la carpeta `tablero/`.
2. `vercel.json` configura a Vercel para usar `tablero/api/index.py` como función serverless.
3. `api/index.py` importa `create_app` desde `app`, instancia la aplicación y expone la variable `app` para que Vercel la sirva.
4. `DATABASE_URL` se configura como variable de entorno en el panel de Vercel (no se sube `.env` a GitHub).

## 7. Reglas de cumplimiento del tablero

- Solo consultas de lectura (`SELECT`) con parámetros (`%s` de psycopg2). Nunca se construye SQL concatenando texto de usuario.
- Una conexión por petición, con `sslmode=require`, cerrada tras cada uso.
- Sin sentencias preparadas.
- `requirements.txt` contiene solo `flask`, `psycopg2-binary` y `python-dotenv`. Nunca `duckdb` ni `pandas`.
- En local se inicia con `uv run`. Nunca se usa `pip`.
