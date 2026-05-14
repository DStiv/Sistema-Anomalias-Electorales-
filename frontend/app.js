const state = {
  data: null,
};

const els = {
  heroConclusion: document.querySelector("#heroConclusion"),
  findingGrid: document.querySelector("#findingGrid"),
  interpretationText: document.querySelector("#interpretationText"),
  timeline: document.querySelector("#timeline"),
  methodList: document.querySelector("#methodList"),
  questionInput: document.querySelector("#questionInput"),
  askButton: document.querySelector("#askButton"),
  questionChips: document.querySelector("#questionChips"),
  assistantAnswer: document.querySelector("#assistantAnswer"),
  topExamples: document.querySelector("#topExamples"),
  artifactLinks: document.querySelector("#artifactLinks"),
};

const numberFormatter = new Intl.NumberFormat("es-CO");
const percentFormatter = new Intl.NumberFormat("es-CO", {
  style: "percent",
  maximumFractionDigits: 2,
});

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

function formatNumber(value) {
  return numberFormatter.format(Number(value));
}

function formatDecimal(value, digits = 2) {
  return numberFormatter.format(Number(value).toFixed(digits));
}

function formatPercent(value) {
  return percentFormatter.format(Number(value));
}

function normalizeText(value) {
  return String(value || "")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .toLowerCase();
}

function methodText(name) {
  const method = state.data.methods.find(
    (item) => normalizeText(item.name) === normalizeText(name),
  );
  return method ? `${method.plain} ${method.why}` : "";
}

function renderFindings() {
  const meta = state.data.metadata;
  const cards = [
    {
      label: "Puestos de votación revisados",
      value: formatNumber(meta.training_rows),
      note: "El modelo calificó cada puesto una vez.",
    },
    {
      label: "Puestos marcados como inusuales",
      value: formatNumber(meta.anomalies),
      note: `${formatPercent(meta.anomaly_rate)} de los puestos revisados.`,
    },
    {
      label: "Umbral de revisión",
      value: formatDecimal(meta.score_threshold),
      note: "Nivel usado para priorizar la revisión.",
    },
    {
      label: "Alertas de calidad",
      value: formatNumber(meta.quality_alerts),
      note: "Registros fuente con alertas graves.",
    },
  ];
  els.findingGrid.innerHTML = cards
    .map(
      (card) => `
        <article class="finding-card">
          <span>${escapeHtml(card.label)}</span>
          <strong>${escapeHtml(card.value)}</strong>
          <em>${escapeHtml(card.note)}</em>
        </article>
      `,
    )
    .join("");
}

function renderTimeline() {
  els.timeline.innerHTML = state.data.plain_language.how_we_arrived
    .map((item) => `<li>${escapeHtml(item)}</li>`)
    .join("");
}

function renderMethods() {
  els.methodList.innerHTML = state.data.methods
    .map(
      (method) => `
        <article class="method-card">
          <strong>${escapeHtml(method.name)}</strong>
          <p>${escapeHtml(method.plain)}</p>
          <p style="margin-top:10px">${escapeHtml(method.why)}</p>
        </article>
      `,
    )
    .join("");
}

function renderQuestions() {
  els.questionChips.innerHTML = state.data.suggested_questions
    .map(
      (item) =>
        `<button type="button" data-question="${escapeHtml(item.question)}">${escapeHtml(item.question)}</button>`,
    )
    .join("");
}

function renderExamples() {
  els.topExamples.innerHTML = state.data.top_examples
    .map(
      (example) => `
        <article class="example-card">
          <div class="example-top">
            <div>
              <strong>${escapeHtml(example.municipio)} - ${escapeHtml(example.puesto)}</strong>
              <span>${escapeHtml(example.departamento)} - ${escapeHtml(example.codigo_puesto)}</span>
            </div>
            <span class="score-pill">${formatDecimal(example.score_anomalia_0_100)}</span>
          </div>
          <p>${escapeHtml(example.razones_anomalia)}</p>
          <div class="example-meta">
            <span>Participación ${formatPercent(example.participacion_pct)}</span>
            <span>${formatNumber(example.voto_total)} votos</span>
            <span>${formatNumber(example.total_censo)} censo</span>
          </div>
        </article>
      `,
    )
    .join("");
}

function renderLinks() {
  const reports = state.data.reports;
  const links = [
    ["Reporte de limpieza", reports.cleaning],
    ["Reporte de entrenamiento", reports.training],
    ["Tabla completa de anomalías", reports.anomalies],
    ["Contexto JSON del explicador", "frontend/data/explainer_data.json"],
  ];
  els.artifactLinks.innerHTML = links
    .map(
      ([label, href]) =>
        `<a href="/${escapeHtml(href)}" target="_blank" rel="noreferrer">${escapeHtml(label)}</a>`,
    )
    .join("");
}

function answerFromQuestion(question) {
  const q = normalizeText(question);
  const data = state.data;
  const meta = data.metadata;
  const topDepartments = data.departments.by_count
    .slice(0, 4)
    .map((item) => `${item.departamento} (${item.anomalies} puestos)`)
    .join(", ");
  const topReasons = data.signals.top_mad_features
    .slice(0, 3)
    .map((item) => item.feature)
    .join(", ");

  const exact = data.suggested_questions.find(
    (item) => normalizeText(item.question) === q,
  );
  if (exact) return exact.answer;

  if (
    q.includes("fraud") ||
    q.includes("fraude") ||
    q.includes("prove") ||
    q.includes("prueba") ||
    q.includes("probar") ||
    q.includes("irregular")
  ) {
    return data.plain_language.what_it_means;
  }

  if (
    q.includes("find") ||
    q.includes("encontro") ||
    q.includes("hallazgo") ||
    q.includes("resumen") ||
    q.includes("summary") ||
    q.includes("result") ||
    q.includes("resultado")
  ) {
    return data.plain_language.main_conclusion;
  }

  if (
    q.includes("why") ||
    q.includes("por que") ||
    q.includes("porque") ||
    q.includes("marco") ||
    q.includes("flag") ||
    q.includes("razon") ||
    q.includes("reason")
  ) {
    return (
      "Un puesto de votación se priorizó cuando se veía inusual en más de una dimensión. " +
      `Entre las señales estadísticas más frecuentes en los casos principales aparecen ${topReasons}. ` +
      "La razón final de cada ejemplo combina MAD, desviación local, Isolation Forest y posibles alertas de calidad de datos."
    );
  }

  if (q.includes("mad")) {
    return methodText("MAD");
  }

  if (
    q.includes("local") ||
    q.includes("peer") ||
    q.includes("pares") ||
    q.includes("municip")
  ) {
    return methodText("Desviación local");
  }

  if (
    q.includes("isolation") ||
    q.includes("forest") ||
    q.includes("machine") ||
    q.includes("maquina") ||
    q.includes("aprendizaje")
  ) {
    return methodText("Isolation Forest");
  }

  if (
    q.includes("where") ||
    q.includes("donde") ||
    q.includes("por donde") ||
    q.includes("departamento") ||
    q.includes("department") ||
    q.includes("review") ||
    q.includes("revision")
  ) {
    return (
      `${data.plain_language.review_priority} Entre los departamentos con más puestos marcados aparecen ${topDepartments}. ` +
      "Esos conteos sirven para priorizar revisión, no para señalar culpabilidad."
    );
  }

  if (q.includes("quality") || q.includes("calidad") || q.includes("census") || q.includes("censo")) {
    return (
      `La etapa de limpieza encontró ${meta.quality_alerts} alertas graves de calidad. ` +
      "Esos casos se conservaron en vez de eliminarse porque los problemas de la fuente pueden ser evidencia importante para revisar."
    );
  }

  if (
    q.includes("strict") ||
    q.includes("estricto") ||
    q.includes("umbral") ||
    q.includes("threshold") ||
    q.includes("2%")
  ) {
    return (
      `El umbral de revisión fue ${formatDecimal(meta.score_threshold)}/100. ` +
      `Isolation Forest usó una configuración de contaminación de ${formatPercent(meta.contamination)}, por eso el modelo se enfocó en los casos más inusuales.`
    );
  }

  return (
    `${data.plain_language.main_conclusion} ` +
    "Puedes preguntar por fraude, por qué se marcó un puesto, MAD, desviación local, Isolation Forest, alertas de calidad o por dónde empezar la revisión."
  );
}

function explainCurrentQuestion() {
  const question = els.questionInput.value.trim();
  if (!question) {
    els.assistantAnswer.textContent = "Escribe una pregunta o elige una de las preguntas sugeridas.";
    return;
  }
  els.assistantAnswer.textContent = answerFromQuestion(question);
}

function bindEvents() {
  els.askButton.addEventListener("click", explainCurrentQuestion);
  els.questionInput.addEventListener("keydown", (event) => {
    if (event.key === "Enter") explainCurrentQuestion();
  });
  els.questionChips.addEventListener("click", (event) => {
    const button = event.target.closest("[data-question]");
    if (!button) return;
    els.questionInput.value = button.dataset.question;
    explainCurrentQuestion();
  });
}

async function init() {
  try {
    const response = await fetch("data/explainer_data.json");
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    state.data = await response.json();

    els.heroConclusion.textContent = state.data.plain_language.main_conclusion;
    els.interpretationText.textContent = state.data.plain_language.what_it_means;
    renderFindings();
    renderTimeline();
    renderMethods();
    renderQuestions();
    renderExamples();
    renderLinks();
    bindEvents();

    els.assistantAnswer.textContent = state.data.suggested_questions[0].answer;
  } catch (error) {
    document.querySelector(".page").insertAdjacentHTML(
      "afterbegin",
      `<div class="error">No se pudieron cargar los datos del explicador: ${escapeHtml(error.message)}</div>`,
    );
  }
}

init();
