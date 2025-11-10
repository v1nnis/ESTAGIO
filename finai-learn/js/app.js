const FIGURE_ENDPOINT = 'data/figures.json';
const INLINE_JSON_ID = 'figures-data';
const PLOTLY_CONFIG = { responsive: true, displayModeBar: false };

function getInlineFigures() {
  const script = document.getElementById(INLINE_JSON_ID);
  if (!script) return null;

  try {
    return JSON.parse(script.textContent);
  } catch (error) {
    console.error('[FinAI Learn] Erro ao interpretar JSON inline:', error);
    return null;
  }
}

async function loadFigures() {
  const inlineFigures = getInlineFigures();

  if (inlineFigures) {
    renderFigures(inlineFigures);
    return;
  }

  try {
    const response = await fetch(FIGURE_ENDPOINT);
    if (!response.ok) {
      throw new Error(`Falha ao carregar dados (${response.status})`);
    }
    const figures = await response.json();
    renderFigures(figures);
  } catch (error) {
    console.error('[FinAI Learn] Erro ao carregar gráficos:', error);
    renderFallback(error);
  }
}

function renderFigures(figures) {
  Object.entries(figures).forEach(([chartId, figure]) => {
    const container = document.getElementById(chartId);
    if (!container) {
      console.warn(`[FinAI Learn] Container não encontrado para ${chartId}`);
      return;
    }

    try {
      Plotly.react(container, figure.data, figure.layout, {
        ...PLOTLY_CONFIG,
        hoverlabel: { bgcolor: '#11131f', bordercolor: '#00cec9', font: { color: '#f8f9ff' } }
      });
    } catch (plotError) {
      console.error(`[FinAI Learn] Erro ao renderizar ${chartId}:`, plotError);
      container.innerHTML = `
        <div class="chart-fallback">
          <p>Não foi possível carregar este gráfico.</p>
          <small>Tente atualizar a página ou verificar o arquivo figures.json.</small>
        </div>
      `;
    }
  });
}

function renderFallback(error) {
  const chartContainers = document.querySelectorAll('.chart');
  chartContainers.forEach((container) => {
    container.innerHTML = `
      <div class="chart-fallback">
        <p>Erro ao carregar os dados dos gráficos.</p>
        <small>${error.message}</small>
      </div>
    `;
  });
}

document.addEventListener('DOMContentLoaded', loadFigures);

