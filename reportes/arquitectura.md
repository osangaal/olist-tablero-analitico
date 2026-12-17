# Arquitectura de la aplicación Flask - Pipeline de datos Olist

## 1. Arbol de carpetas y archivos de app

```
app/
├── main.py                     # Punto de entrada: crea la app Flask y arranca en http://localhost:5000
├── models/
│   ├── __init__.py
│   ├── db.py                   # Conexion de lectura sola a olist.duckdb (se cierra tras cada consulta)
│   └── pipeline.py             # Ejecuta los scripts de pipeline/ como procesos aparte y lee su estado
├── controllers/
│   ├── __init__.py
│   └── main.py                 # Rutas de Flask: pantalla principal, ejecutar scripts, estado DB, informes
├── views/
│   └── templates/
│       ├── __init__.py
│       ├── base.html           # Plantilla base con CSS y menu (inicio, ejecutar, estado DB, informes)
│       └── index.html          # Pantalla principal: botones, estados, panel DB y pestañas de informes
└── static/
    ├── __init__.py
    ├── css/
    │   └── style.css           # Estilos: colores para sin ejecutar / correcto / error, diseno sobrio
    └── js/
        └── app.js              # Interactividad: llamado a rutas, actualizacion de estados sin recargar
```

Archivos de soporte en la raiz del proyecto (no dentro de app/):
- `iniciar_app.bat` — usa `uv run python app/main.py` y abre el navegador en http://localhost:5000
- `pipeline/01_perfilar.py`, `02_limpiar.py`, `03_validar.py`, `04_modelar.py`
- `reportes/inventario.md`, `reportes/bitacora.md`, `reportes/reporte_validacion.md`
- `olist.duckdb` (esquemas crudo, limpio, estrella)

## 2. Responsabilidad de cada archivo

| Archivo | Responsabilidad |
|---|---|
| `app/main.py` | Instancia la aplicacion Flask, registra el blueprint de controladores y arranca el servidor en puerto 5000. |
| `app/models/__init__.py` | Paquete de modelos. |
| `app/models/db.py` | Abre `olist.duckdb` en modo solo lectura (`read_only=True`), ejecuta consultas y cierra la conexion tras cada uso. Nunca escribe. |
| `app/models/pipeline.py` | Ejecuta `uv run pipeline/0X_*.py` como subprocess aparte, captura codigo de salida, hora de inicio/fin y duracion. No modifica scripts ni datos. |
| `app/controllers/__init__.py` | Paquete de controladores. |
| `app/controllers/main.py` | Blueprint de Flask con todas las rutas. Orquesta peticiones: llama a modelos y renderiza plantillas. No contiene logica de negocio ni limpieza de datos. |
| `app/views/templates/__init__.py` | Paquete de vistas. |
| `app/views/templates/base.html` | Plantilla base con menu de navegacion y CSS embebido. Las demas paginas extienden esta plantilla. |
| `app/views/templates/index.html` | Pantalla principal: cuatro botones ordenados, boton pipeline completo, estados al lado de cada boton, panel de estado de la BD y pestañas de informes. |
| `app/static/__init__.py` | Paquete de archivos estaticos. |
| `app/static/css/style.css` | Estilos visuales: colores para estados (sin ejecutar, correcto, error), diseno sobrio en espanol, apto para portatil. |
| `app/static/js/app.js` | Logica de frontend: llamado asincronico a rutas, actualizacion de estados y duraciones sin recargar la pagina. |

## 3. Rutas de Flask y datos entregados a la vista

| Ruta | Metodo | Datos entregados a la vista |
|---|---|---|
| `/` | GET | Estado de cada script (sin ejecutar / correcto / error), hora ultima ejecucion, duracion. Estado de habilitacion del boton "4. Modelar" (depende de existencia y contenido de `reportes/reporte_validacion.md`). |
| `/ejecutar/<script>` | POST | Ejecuta `pipeline/0X_<script>.py` como proceso aparte. Devuelve JSON: `ok`, `mensaje`, `duracion_segundos`, `hora_fin`. |
| `/ejecutar_todo` | POST | Ejecuta los 4 scripts en orden (01, 02, 03, 04). Se detiene si uno falla. Devuelve JSON con resultado de cada etapa y etapa donde fallo (si aplica). |
| `/estado_db` | GET | Filas de cada tabla de los esquemas crudo, limpio y estrella. Dos cifras grandes: filas de `hechos_ventas` y suma de `precio` de `hechos_ventas`. |
| `/informe/<nombre>` | GET | Contenido de Markdown del informe solicitado (`inventario`, `bitacora`, `reporte_validacion`). Listado de informes disponibles. |

## 4. Contrato backend-frontend

- El backend nunca modifica `olist.duckdb` ni los scripts de `pipeline/`. Todas las consultas a DuckDB son en modo solo lectura y la conexión se cierra tras cada consulta.
- Cada script de pipeline se ejecuta como un proceso aparte con el mismo interprete Python del proyecto (`uv run`).
- El frontend recibe datos JSON de las rutas de ejecucion y de estado, y HTML renderizado de las rutas de informe y estado de BD.
- Los estados se muestran con colores y texto sin que el usuario tenga que leer codigo: gris/azul para "sin ejecutar", verde para "correcto", rojo para "con error".
- El boton "4. Modelar" se deshabilita si `reportes/reporte_validacion.md` no existe o contiene alguna regla con resultado FALLIDA.

## 5. Reglas de la aplicación cumplidas

- Cada script se ejecuta como un proceso aparte, con el mismo Python del proyecto.
- La aplicación consulta `olist.duckdb` en modo solo lectura y cierra la conexión después de cada consulta.
- Flask se instala con `uv add`. La aplicación se inicia con `iniciar_app.bat`, que usa `uv run` y abre el navegador.
