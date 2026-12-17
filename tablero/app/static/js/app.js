/* Tablero Analítico Olist - Lógica frontend */

const API_DATOS = '/api/datos';
const API_FILTROS = '/api/filtros';

/* Registrar plugin de etiquetas en Chart.js */
Chart.register(ChartDataLabels);

/* Mapa de siglas de estados brasileños a nombre completo en español */
const NOMBRES_ESTADOS = {
  'AC': 'Acre',
  'AL': 'Alagoas',
  'AP': 'Amapá',
  'AM': 'Amazonas',
  'BA': 'Bahía',
  'CE': 'Ceará',
  'DF': 'Distrito Federal',
  'ES': 'Espírito Santo',
  'GO': 'Goiás',
  'MA': 'Maranhão',
  'MT': 'Mato Grosso',
  'MS': 'Mato Grosso del Sur',
  'MG': 'Minas Gerais',
  'PA': 'Pará',
  'PB': 'Paraíba',
  'PR': 'Paraná',
  'PE': 'Pernambuco',
  'PI': 'Piauí',
  'RJ': 'Río de Janeiro',
  'RN': 'Río Grande del Norte',
  'RS': 'Río Grande del Sur',
  'RO': 'Rondônia',
  'RR': 'Roraima',
  'SC': 'Santa Catarina',
  'SP': 'São Paulo',
  'SE': 'Sergipe',
  'TO': 'Tocantins'
};

function estadoCompleto(sigla) {
  return NOMBRES_ESTADOS[sigla] || sigla;
}

const TIPO_PAGO_ESP = {
  credit_card: 'Tarjeta de crédito',
  boleto: 'Boleto bancario',
  voucher: 'Bono',
  debit_card: 'Tarjeta débito',
  not_defined: 'No definido'
};

let graficos = {};
let datosActuales = null;

function formatearNumero(n, decimales = 0) {
  if (n == null) return '0';
  const abs = Math.abs(n);
  const entero = Math.floor(abs);
  const parteEntera = entero.toLocaleString('es-CO');
  if (decimales > 0) {
    const fraccion = (abs - entero).toFixed(decimales).split('.')[1];
    return parteEntera + ',' + fraccion;
  }
  return parteEntera;
}

function formatearMoneda(n) {
  if (n == null) return 'R$ 0';
  return 'R$ ' + formatearNumero(n, 2);
}

function mostrarAlerta(mensaje) {
  const el = document.getElementById('alerta');
  el.textContent = mensaje;
  el.style.display = 'block';
}

function ocultarAlerta() {
  document.getElementById('alerta').style.display = 'none';
}

function mostrarCargando() {
  document.getElementById('cargando').style.display = 'block';
  document.getElementById('contenido').style.display = 'none';
}

function ocultarCargando() {
  document.getElementById('cargando').style.display = 'none';
  document.getElementById('contenido').style.display = 'block';
}

function actualizarIndicadores(d) {
  const i = d.indicadores;
  document.getElementById('ind-ventas').textContent = formatearMoneda(i.ventas);
  document.getElementById('ind-pedidos').textContent = formatearNumero(i.pedidos);
  document.getElementById('ind-ticket').textContent = formatearMoneda(i.ticket_promedio);
  document.getElementById('ind-clientes').textContent = formatearNumero(i.clientes);
  document.getElementById('ind-calificacion').textContent = i.calificacion_promedio != null ? i.calificacion_promedio.toFixed(2) : '—';
  document.getElementById('ind-tardias').textContent = (i.porcentaje_entrega_tardia != null ? i.porcentaje_entrega_tardia.toFixed(1) : '—') + ' %';
}

function destruirGraficos() {
  Object.values(graficos).forEach(g => g.destroy());
  graficos = {};
}

function crearGraficoLinea(id, datos, etiquetas) {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, {
    type: 'line',
    data: { labels: etiquetas, datasets: [{ label: 'Ventas', data: datos, borderColor: '#22304C', backgroundColor: 'rgba(34,48,76,0.1)', fill: true, tension: 0.3, pointRadius: 3 }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true, ticks: { callback: v => 'R$ ' + formatearNumero(v, 0) } } } }
  });
}

function crearGraficoBarrasHorizontales(id, etiquetas, datos) {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, {
    type: 'bar',
    data: { labels: etiquetas, datasets: [{ label: 'Ventas', data: datos, backgroundColor: '#22304C' }] },
    options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { x: { beginAtZero: true, ticks: { callback: v => 'R$ ' + formatearNumero(v, 0) } } } }
  });
}

function crearGraficoBarras(id, etiquetas, datos, color = '#22304C') {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, {
    type: 'bar',
    data: { labels: etiquetas, datasets: [{ label: 'Valor', data: datos, backgroundColor: color }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { display: false } }, scales: { y: { beginAtZero: true } } }
  });
}

function crearGraficoAnillo(id, etiquetas, datos) {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, {
    type: 'doughnut',
    data: { labels: etiquetas, datasets: [{ data: datos, backgroundColor: ['#22304C','#B4552F','#2E7D5B','#5C6B85','#8B9FB2'] }] },
    options: { responsive: true, maintainAspectRatio: false, plugins: { legend: { position: 'bottom' } } }
  });
}

function crearGraficoPareto(id, etiquetas, datos, acumulado) {
  const ctx = document.getElementById(id).getContext('2d');
  return new Chart(ctx, {
    type: 'bar',
    data: {
      labels: etiquetas,
      datasets: [
        { label: 'Ventas', data: datos, backgroundColor: '#22304C' },
        { label: '% Acumulado', data: acumulado, type: 'line', borderColor: '#B4552F', backgroundColor: 'transparent', yAxisID: 'y1', fill: false, tension: 0.3 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { beginAtZero: true },
        y: { beginAtZero: true, ticks: { callback: v => 'R$ ' + formatearNumero(v, 0) } },
        y1: { position: 'right', min: 0, max: 100, ticks: { callback: v => v + '%' } }
      }
    }
  });
}

function pintarP1(d) {
  const contenedor = document.getElementById('grafico-ventas-mes');
  const etiquetas = d.ventas_por_mes.map(x => x.mes);
  const valores = d.ventas_por_mes.map(x => x.ventas);
  destruirGraficos();
  graficos.p1 = crearGraficoLinea('grafico-ventas-mes', valores, etiquetas);

  const mejor = d.ventas_por_mes.reduce((a, b) => a.ventas > b.ventas ? a : b);
  document.getElementById('lectura-p1').textContent =
    'En ' + mejor.mes + ' se alcanzó la mayor venta con R$ ' + formatearNumero(mejor.ventas, 0) + '.';
}

function pintarP2(d) {
  const cat = d.categorias;
  const etiquetas = cat.map(c => c.categoria);
  const valores = cat.map(c => c.ventas);
  const acumulado = cat.map(c => c.porcentaje_acumulado);
  graficos.p2 = crearGraficoPareto('grafico-categorias', etiquetas, valores, acumulado);

  const top = cat[0];
  document.getElementById('lectura-p2').textContent =
    top.categoria + ' concentra el ' + top.porcentaje.toFixed(1) + '% de las ventas.';
}

function pintarP3(d) {
  const est = d.estados;
  const total = est.reduce((s, e) => s + e.clientes, 0);
  const etiquetas = est.map(e => estadoCompleto(e.estado) + ' (' + e.estado + ')');
  const valores = est.map(e => e.clientes);
  const porcentajes = est.map(e => total ? (e.clientes / total * 100) : 0);

  const ctx = document.getElementById('grafico-estados').getContext('2d');
  graficos.p3 = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: etiquetas,
      datasets: [{
        label: 'Clientes',
        data: valores,
        backgroundColor: '#22304C'
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: function(ctx) {
              return ctx.parsed.y.toLocaleString('es-CO') + ' clientes (' + porcentajes[ctx.dataIndex].toFixed(1) + '%)';
            }
          }
        },
        datalabels: {
          anchor: 'end',
          align: 'end',
          color: '#22304C',
          font: { weight: 'bold', size: 10 },
          formatter: function(value, ctx) {
            return porcentajes[ctx.dataIndex].toFixed(1) + '%';
          }
        }
      },
      scales: {
        y: { beginAtZero: true }
      }
    }
  });

  const top = est[0];
  document.getElementById('lectura-p3').textContent =
    estadoCompleto(top.estado) + ' (' + top.estado + ') concentra ' + top.clientes.toLocaleString('es-CO') + ' clientes (' + (total ? (top.clientes / total * 100).toFixed(1) : '0') + '%).';
}

function pintarP4(d) {
  const pag = d.pagos;
  const etiquetas = pag.map(p => TIPO_PAGO_ESP[p.tipo] || p.tipo);
  const valores = pag.map(p => p.porcentaje_pedidos);
  graficos.p4 = crearGraficoAnillo('grafico-pagos', etiquetas, valores);

  const top = pag[0];
  document.getElementById('lectura-p4').textContent =
    (TIPO_PAGO_ESP[top.tipo] || top.tipo) + ' representa el ' + top.porcentaje_pedidos.toFixed(1) + '% de los pedidos.';
}

function pintarP5(d) {
  const ent = d.entrega_por_mes;
  const etiquetas = ent.map(e => e.mes);
  const valores = ent.map(e => e.dias_promedio);
  const tardio = ent.map(e => e.porcentaje_tardio);
  const ctx = document.getElementById('grafico-entrega').getContext('2d');
  graficos.p5 = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: etiquetas,
      datasets: [
        { label: 'Días promedio', data: valores, backgroundColor: '#22304C' },
        { label: '% Tardío', data: tardio, type: 'line', borderColor: '#B4552F', backgroundColor: 'transparent', yAxisID: 'y1', fill: false, tension: 0.3 }
      ]
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { display: false } },
      scales: {
        x: { beginAtZero: true },
        y: { beginAtZero: true, title: { display: true, text: 'Días promedio' } },
        y1: { position: 'right', min: 0, max: 100, title: { display: true, text: '% Entregas tardías' } }
      }
    }
  });

  const promedioTardio = d.indicadores.porcentaje_entrega_tardia;
  document.getElementById('lectura-p5').textContent =
    'El ' + promedioTardio.toFixed(1) + '% de las entregas llegan tarde.';
}

function pintarP6(d) {
  const sat = d.satisfaccion;
  const distribucion = sat.distribucion || {};
  const etiquetas = ['1', '2', '3', '4', '5'];
  const valores = etiquetas.map(e => distribucion[e] || 0);
  const ctx = document.getElementById('grafico-satisfaccion').getContext('2d');
  graficos.p6 = crearGraficoBarras('grafico-satisfaccion', etiquetas, valores, '#5C6B85');

  document.getElementById('cifra-promedio-a-tiempo').textContent = sat.promedio_a_tiempo != null ? sat.promedio_a_tiempo.toFixed(2) : '—';
  document.getElementById('cifra-promedio-tardia').textContent = sat.promedio_tardia != null ? sat.promedio_tardia.toFixed(2) : '—';

  const promTiempo = sat.promedio_a_tiempo != null ? sat.promedio_a_tiempo.toFixed(2) : '—';
  const promTardia = sat.promedio_tardia != null ? sat.promedio_tardia.toFixed(2) : '—';
  document.getElementById('lectura-p6').textContent =
    'Calificación promedio a tiempo: ' + promTiempo + ' · entregas tardías: ' + promTardia + '.';
}

function pintarP7(d) {
  const tbody = document.getElementById('tbody-vendedores');
  tbody.innerHTML = '';
  d.vendedores.forEach((v, i) => {
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + (i + 1) + '</td>' +
      '<td>' + (v.id_vendedor || '').substring(0, 8) + '</td>' +
      '<td>' + (v.ciudad || '—') + '</td>' +
      '<td>' + (v.estado ? estadoCompleto(v.estado) + ' (' + v.estado + ')' : '—') + '</td>' +
      '<td>' + formatearMoneda(v.ventas) + '</td>' +
      '<td>' + formatearNumero(v.pedidos) + '</td>';
    tbody.appendChild(tr);
  });

  const top = d.vendedores[0];
  document.getElementById('lectura-p7').textContent =
    top.ciudad + ' (' + (top.estado ? estadoCompleto(top.estado) : '—') + ') concentra al vendedor con mayores ventas: R$ ' + formatearNumero(top.ventas, 0) + '.';
}

function cargarFiltros() {
  fetch(API_FILTROS)
    .then(r => r.json())
    .then(data => {
      const selAnio = document.getElementById('filtro-anio');
      const selEstado = document.getElementById('filtro-estado');

      selAnio.innerHTML = '<option value="">Todos</option>';
      (data.anios || []).forEach(a => {
        const o = document.createElement('option');
        o.value = a;
        o.textContent = a;
        selAnio.appendChild(o);
      });

      selEstado.innerHTML = '<option value="">Todos</option>';
      (data.estados || []).forEach(e => {
        const o = document.createElement('option');
        o.value = e;
        o.textContent = estadoCompleto(e) + ' (' + e + ')';
        selEstado.appendChild(o);
      });
    })
    .catch(() => {
      mostrarAlerta('No se pudieron cargar los filtros.');
    });
}

function cargarDatos() {
  mostrarCargando();
  ocultarAlerta();
  destruirGraficos();

  const anio = document.getElementById('filtro-anio').value;
  const estado = document.getElementById('filtro-estado').value;

  const params = new URLSearchParams();
  if (anio) params.set('anio', anio);
  if (estado) params.set('estado', estado);

  const controlador = new AbortController();
  const timeoutId = setTimeout(function() { controlador.abort(); }, 20000);

  fetch(API_DATOS + '?' + params.toString(), { signal: controlador.signal })
    .then(r => {
      clearTimeout(timeoutId);
      if (!r.ok) throw new Error('Error del servidor');
      return r.json();
    })
    .then(data => {
      if (data.error) {
        mostrarAlerta(data.error);
        ocultarCargando();
        return;
      }
      datosActuales = data;
      actualizarIndicadores(data);
      pintarP1(data);
      pintarP2(data);
      pintarP3(data);
      pintarP4(data);
      pintarP5(data);
      pintarP6(data);
      pintarP7(data);
      document.getElementById('fecha-consulta').textContent = new Date().toLocaleString('es-CO');
      ocultarCargando();
    })
    .catch(function(err) {
      clearTimeout(timeoutId);
      if (err.name === 'AbortError') {
        mostrarAlerta('La consulta tardó demasiado. Intente de nuevo o seleccione filtros más específicos.');
      } else {
        mostrarAlerta('No se pudieron cargar los datos. Intente de nuevo.');
      }
      ocultarCargando();
    });
}

function limpiarFiltros() {
  document.getElementById('filtro-anio').value = '';
  document.getElementById('filtro-estado').value = '';
  cargarDatos();
}

document.addEventListener('DOMContentLoaded', () => {
  cargarFiltros();
  cargarDatos();

  document.getElementById('filtro-anio').addEventListener('change', cargarDatos);
  document.getElementById('filtro-estado').addEventListener('change', cargarDatos);
  document.getElementById('btn-limpiar').addEventListener('click', limpiarFiltros);
});
