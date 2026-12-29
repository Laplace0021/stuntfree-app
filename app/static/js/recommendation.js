function splitRecommendation(text) {
  return String(text || "")
    .split(/\s+(?=\d+\.\s)|\n+/)
    .map(point => point.replace(/^\d+\.\s*/, "").trim())
    .filter(Boolean);
}

function showRecommendation(card, text, saved) {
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
    note.textContent = "Saran berhasil dibuat, tetapi belum tersimpan ke Appwrite.";
    detailsRoot.append(note);
  }
}

async function generateRecommendation(card) {
  if (card.dataset.loading === "true") return;
  const status = card.querySelector("[data-recommendation-status]");
  const detailsRoot = card.querySelector("[data-recommendation-details]");
  card.dataset.loading = "true";
  card.setAttribute("aria-busy", "true");
  status.textContent = "Gemma sedang membaca pengukuran dan menyiapkan rekomendasi…";
  detailsRoot.replaceChildren();

  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), 55000);
  try {
    let data = null;
    for (let attempt = 0; attempt < 2; attempt += 1) {
      try {
        const response = await fetch(card.dataset.url, {
          method: "POST",
          headers: { "Accept": "application/json", "X-CSRFToken": card.dataset.csrf },
          credentials: "same-origin",
          cache: "no-store",
          signal: controller.signal
        });
        if (response.redirected) throw new Error("Sesi login berakhir. Muat ulang halaman.");
        const result = await response.json();
        if (!response.ok) {
          if (attempt === 0 && result.retryable) {
            status.textContent = "Gemma sedang sibuk. Menunggu sebentar lalu mencoba lagi…";
            await new Promise(resolve => setTimeout(resolve, 2000));
            continue;
          }
          throw new Error(result.error || "Rekomendasi belum tersedia.");
        }
        data = result;
        break;
      } catch (error) {
        if (attempt === 0 && error.name === "TypeError") {
          status.textContent = "Koneksi terganggu. Mencoba sekali lagi…";
          await new Promise(resolve => setTimeout(resolve, 1500));
          continue;
        }
        throw error;
      }
    }
    if (!data) throw new Error("Gemma belum memberi rekomendasi. Pengukuran tetap tersimpan.");
    showRecommendation(card, data.teks, data.saved !== false);
    card.classList.remove("recommendation-pending");
  } catch (error) {
    status.textContent = error.name === "AbortError"
      ? "Waktu tunggu rekomendasi habis. Pengukuran tetap tersimpan; muat ulang nanti untuk mencoba lagi."
      : error instanceof TypeError || error instanceof SyntaxError
        ? "Koneksi rekomendasi terganggu. Pengukuran tetap tersimpan; muat ulang nanti untuk mencoba lagi."
        : `${error.message} Pengukuran tetap tersimpan.`;
  } finally {
    clearTimeout(timer);
    card.dataset.loading = "false";
    card.setAttribute("aria-busy", "false");
  }
}

document.querySelectorAll("[data-recommendation-generation]").forEach((card) => {
  if (card.dataset.auto === "true") generateRecommendation(card);
});
