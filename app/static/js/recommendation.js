function splitRecommendation(text) {
  return String(text || "")
    .split(/\s+(?=\d+\.\s)|\n+/)
    .map(point => point.replace(/^\d+\.\s*/, "").trim())
    .filter(Boolean);
}

function showRecommendationDetails(card, text, saved) {
  const status = card.querySelector("[data-recommendation-status]");
  const detailsRoot = card.querySelector("[data-recommendation-details]");
  const points = splitRecommendation(text);
  const preview = document.createElement("p");
  preview.className = "recommendation-preview";
  preview.textContent = points.length ? `1. ${points[0]}` : "Rekomendasi berhasil dibuat.";
  status.replaceWith(preview);
  detailsRoot.replaceChildren();

  if (points.length > 1) {
    const details = document.createElement("details");
    details.className = "recommendation-details";
    const summary = document.createElement("summary");
    summary.textContent = "Lihat lebih lengkap";
    const list = document.createElement("ol");
    list.start = 2;
    for (const point of points.slice(1)) {
      const item = document.createElement("li");
      item.textContent = point;
      list.append(item);
    }
    details.append(summary, list);
    detailsRoot.append(details);
  }

  if (!saved) {
    const note = document.createElement("p");
    note.className = "recommendation-save-note";
    note.textContent = "Saran dibuat, tetapi belum tersimpan. Muat ulang halaman untuk mencoba lagi.";
    detailsRoot.append(note);
  }
}

async function generateRecommendation(card) {
  if (card.dataset.loading === "true") return;
  const status = card.querySelector("[data-recommendation-status]");
  const detailsRoot = card.querySelector("[data-recommendation-details]");
  card.dataset.loading = "true";
  card.setAttribute("aria-busy", "true");
  status.textContent = "Gemma sedang membaca hasil pengukuran dan menyiapkan saran…";
  detailsRoot.replaceChildren();

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 45000);
  let canRetry = true;
  try {
    const response = await fetch(card.dataset.url, {
      method: "POST",
      headers: { "Accept": "application/json", "X-CSRFToken": card.dataset.csrf },
      credentials: "same-origin",
      cache: "no-store",
      signal: controller.signal
    });
    if (response.redirected) {
      canRetry = false;
      throw new Error("Sesi login berakhir. Muat ulang halaman.");
    }
    const data = await response.json();
    if (!response.ok) {
      canRetry = Boolean(data.retryable) || response.status >= 500;
      throw new Error(data.error || "Rekomendasi belum tersedia.");
    }
    showRecommendationDetails(card, data.teks, data.saved !== false);
    card.classList.remove("recommendation-pending");
  } catch (error) {
    status.textContent = error.name === "AbortError"
      ? "Waktu tunggu rekomendasi habis. Pengukuran tetap tersimpan."
      : error instanceof TypeError || error instanceof SyntaxError
        ? "Koneksi terganggu. Pengukuran tetap tersimpan."
        : error.message;
    if (canRetry) {
      const retry = document.createElement("button");
      retry.type = "button";
      retry.textContent = "Coba lagi";
      retry.addEventListener("click", () => generateRecommendation(card));
      detailsRoot.append(retry);
    }
  } finally {
    clearTimeout(timer);
    card.dataset.loading = "false";
    card.setAttribute("aria-busy", "false");
  }
}

document.querySelectorAll("[data-recommendation-generation]").forEach((card) => {
  if (card.dataset.auto === "true") generateRecommendation(card);
});
