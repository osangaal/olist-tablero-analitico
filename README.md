# App Web MarketPlace · Tablero Analítico Olist

**Dashboard interactivo del marketplace brasileño Olist** — responde 7 preguntas de negocio sobre ventas, entregas y satisfacción. Datos en Supabase (PostgreSQL) y frontend con Flask + Chart.js. Desplegable en Vercel.

---

## Contenido

- [Tablero analítico (app web)](#tablero-analitico)
- [Pipeline de datos ETL](#pipeline-de-datos)
- [Estructura del proyecto](#estructura)
- [Inicio rápido en local](#inicio-rapido-en-local)
- [Despliegue en Vercel](#despliegue-en-vercel)
- [API del tablero](#api-del-tablero)
- [Tecnologías](#tecnologias)

---

## Tablero analítico

Siete preguntas de negocio sobre el marketplace Olist (99.441 pedidos, 112.650 productos vendidos, 2016-2018):

| # | Pregunta | Visualización |
|---|---|---|
| 1 | ¿Cuánto vendemos y cómo evolucionan las ventas mes a mes? | Gráfico de línea |
| 2 | ¿Qué categorías concentran las ventas? (Pareto) | Barras horizontales + línea de acumulado |
| 3 | ¿En qué estados de Brasil están nuestros clientes? | Barras con porcentaje |
| 4 | ¿Cómo pagan los clientes? | Gráfico de anillo |
| 5 | ¿Entregamos a tiempo? | Barras + línea de porcentaje tardío |
| 6 | ¿Qué tan satisfechos quedan los clientes y cuánto pesa una entrega tardía? | Barras de calificaciones + comparativa |
| 7 | ¿Quiénes son los vendedores que más venden? | Tabla top 10 |

### Filtros

- **Año:** Todos, 2016, 2017, 2018
- **Estado del cliente:** Todos o cada estado brasileño (nombres completos traducidos)

### KPIS principales

| Indicador | Valor |
|---|---|
| Ventas totales | R$ 13.591.643,70 |
| Pedidos | 98.666 |
| Ticket promedio | R$ 137,75 |
| Clientes únicos | 96.096 |
| Calificación promedio | 4,10 / 5,00 |
| Entregas tardías | 7,82 % |

### Captura de pantalla

> *(Agrega aquí una imagen del tablero una vez desplegado)*

---

## Pipeline de datos

El pipeline transforma los 8 CSV originales de Olist en un modelo estrella en Supabase. Cada etapa es un script independiente:

| Script | Descripción |
|---|---|
| `01_perfilar.py` | Lee los CSV y los carga al esquema `crudo` en DuckDB |
| `02_limpiar.py` | Tipifica columnas, traduce nombres, maneja nulos y duplicados |
| `03_validar.py` | Verifica 8 reglas de negocio contra el esquema `limpio` |
| `04_modelar.py` | Construye el modelo estrella (hechos + dimensiones) en DuckDB |
| `05_publicar_supabase.py` | Publica el esquema estrella desde DuckDB a Supabase |
| `06_resumenes_supabase.py` | Crea tablas preagregadas en Supabase para acelerar el tablero |

### Modelo estrella

```
hechos_ventas (112.650 filas)
├── dim_cliente   (99.441) — id_cliente, id_cliente_unico, ciudad, estado
├── dim_producto  (32.951) — id_producto, categoria, categoria_ingles, peso_g
├── dim_vendedor  ( 3.095) — id_vendedor, ciudad, estado
├── dim_fecha     (   774) — fecha, anio, trimestre, mes, dia, dia_semana
└── dim_pedido    (99.441) — id_pedido, estado, tipo_pago, calificacion,
                             dias_entrega, entrega_tardia
```

### Reportes generados

Todos en la carpeta `reportes/`:

| Reporte | Contenido |
|---|---|
| `inventario.md` | Calidad de datos crudos: nulos, tipos, filas |
| `bitacora.md` | Decisiones de limpieza aplicadas |
| `reporte_validacion.md` | 8 reglas de negocio verificadas (APROBADAS) |
| `resumen_estrella.md` | Consistencia del modelo estrella |
| `publicacion_supabase.md` | Verificación de la publicación en Supabase |
| `velocidad_tablero.md` | Tiempos de consulta antes/después de optimizaciones |

---

## Estructura

```
Proyecto_Market_Place/
├── pipeline/               # Scripts ETL (01 al 06)
├── reportes/               # Documentación e informes
├── tablero/                # Aplicación web (desplegable en Vercel)
│   ├── api/index.py        # Punto de entrada para Vercel
│   ├── app/
│   │   ├── __init__.py     # create_app() de Flask
│   │   ├── controllers/    # Rutas Flask (main.py)
│   │   ├── models/         # db.py + consultas.py
│   │   ├── views/templates/# index.html
│   │   └── static/         # style.css + app.js
│   ├── iniciar_local.py    # Arranque en localhost:5000
│   ├── requirements.txt    # Dependencias para Vercel
│   └── vercel.json         # Configuración de despliegue
├── Insumos/                # CSV originales (solo lectura)
├── .env                    # DATABASE_URL (no se sube a git)
├── .gitignore
├── AGENTS.md               # Reglas del proyecto
├── pyproject.toml          # Gestión con uv
└── README.md
```

---

## Inicio rápido en local

### Requisitos

- Python 3.12+
- [uv](https://docs.astral.sh/uv/) (gestor de proyectos)
- Una base PostgreSQL en Supabase con el modelo estrella publicado

### Pasos

```bash
# 1. Clonar el repositorio
git clone https://github.com/osangaal/App_Web_MarketPlace.git
cd App_Web_MarketPlace

# 2. Instalar dependencias del proyecto (pipeline ETL)
uv sync

# 3. Configurar conexion a Supabase
#    Crear archivo .env en la raiz con:
#    DATABASE_URL=postgresql://usuario:clave@host:5432/postgres?sslmode=require

# 4. Ejecutar el pipeline completo (opcional, si se parte desde cero)
uv run pipeline/01_perfilar.py
uv run pipeline/02_limpiar.py
uv run pipeline/03_validar.py
uv run pipeline/04_modelar.py
uv run pipeline/05_publicar_supabase.py
uv run pipeline/06_resumenes_supabase.py

# 5. Iniciar el tablero
uv run tablero/iniciar_local.py
#    Abrir http://localhost:5000 en el navegador
```

### Solo el tablero (si ya tienes Supabase poblado)

```bash
cd tablero
pip install -r requirements.txt   # o usar: uv pip install -r requirements.txt
# Configurar DATABASE_URL como variable de entorno
uv run iniciar_local.py
```

---

## Despliegue en Vercel

1. Sube el repositorio a GitHub.
2. Conecta el repositorio en [vercel.com](https://vercel.com).
3. Configura el **Framework Preset** como `Other`.
4. Configura la variable de entorno:
   - **`DATABASE_URL`**: la cadena de conexion a Supabase (con `sslmode=require`).
5. En **Root Directory** ingresa `tablero/`.
6. Haz clic en **Deploy**.

> El archivo `vercel.json` ya configura `api/index.py` como punto de entrada.

---

## API del tablero

Todas las rutas devuelven JSON.

### `GET /api/datos`

Parámetros opcionales: `?anio=2018&estado=SP`

```json
{
  "indicadores": {
    "ventas": 13591643.70,
    "flete": 2256599.44,
    "pedidos": 98666,
    "ticket_promedio": 137.75,
    "clientes": 95420,
    "calificacion_promedio": 4.10,
    "porcentaje_entrega_tardia": 7.82
  },
  "ventas_por_mes": [
    { "mes": "2017-01", "ventas": 120312.87, "pedidos": 789 }
  ],
  "categorias": [
    { "categoria": "beleza_saude", "ventas": 1258681.34,
      "porcentaje": 14.85, "porcentaje_acumulado": 14.85 }
  ],
  "estados": [
    { "estado": "SP", "clientes": 40280, "pedidos": 41375 }
  ],
  "pagos": [
    { "tipo": "credit_card", "porcentaje_pedidos": 75.49 }
  ],
  "entrega_por_mes": [
    { "mes": "2017-01", "dias_promedio": 16.29, "porcentaje_tardio": 2.85 }
  ],
  "satisfaccion": {
    "distribucion": { "1": 10824, "2": 3069, "3": 8080, "4": 19006, "5": 56938 },
    "promedio_a_tiempo": 1.76,
    "promedio_tardia": 2.57
  },
  "vendedores": [
    { "id_vendedor": "4869f7a5...", "ciudad": "guariba",
      "estado": "SP", "ventas": 229472.63, "pedidos": 1132 }
  ]
}
```

### `GET /api/filtros`

```json
{
  "anios": [2016, 2017, 2018],
  "estados": ["AC", "AL", "AM", ...]
}
```

### `GET /salud`

```json
{ "estado": "ok", "mensaje": "Conexion a Supabase correcta" }
```

---

## Tecnologias

| Capa | Tecnología |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript (vanilla), Chart.js 4.4.7, chartjs-plugin-datalabels |
| **Backend** | Python 3.12+, Flask 3.1 |
| **Base de datos** | PostgreSQL (Supabase) con modelo estrella + tablas resumen |
| **ETL** | DuckDB, pandas, Python |
| **Gestión de proyectos** | uv |
| **Despliegue** | Vercel (serverless Python) |

### Buenas prácticas aplicadas

- **Modelo estrella** en base de datos (hechos + dimensiones)
- **Tablas resumen** preagregadas para consultas rápidas
- **Una sola conexión** por petición (evita múltiples handshakes SSL)
- **Cache en memoria** de 10 minutos para respuestas repetidas
- **Consultas parametrizadas** (nunca se concatena SQL)
- **Sin secretos en el código** — `DATABASE_URL` solo via `.env` o variable de entorno en Vercel
- **Nombres en español** en tablas, columnas y reportes
- **Diseño responsivo** (escritorio, tablet y celular)

---

## Licencia

Proyecto académico — Universidad Fundepos · Técnico en IA Empresarial · Módulo 4
Grupo Miércoles · 2026