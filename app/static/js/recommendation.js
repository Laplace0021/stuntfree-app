async function generateRecommendation(card) {
  if (card.dataset.loading === "true") return;
  const status = card.querySelector("[data-recommendation-status]");
  const retryButton = card.querySelector("[data-recommendation-retry]");
  card.dataset.loading = "true";
  card.setAttribute("aria-busy", "true");
  retryButton.hidden = true;
  status.textContent = "Gemma sedang membaca hasil pengukuran dan menyiapkan saran…";

  try {
    let data = null;
    for (let attempt = 0; attempt < 2; attempt += 1) {
      try {
        const response = await fetch(card.dataset.url, {
          method: "POST",
          headers: {
            "Accept": "application/json",
            "X-CSRFToken": card.dataset.csrf
          },
          credentials: "same-origin",
          cache: "no-store"
        });
        if (response.redirected) throw new Error("Sesi login berakhir. Muat ulang halaman.");
        const result = await response.json();
        if (!response.ok) {
          if (attempt === 0 && result.retryable) {
            status.textContent = "Gemma sedang sibuk. Menunggu sebentar lalu mencoba lagi…";
            await new Promise(resolve => setTimeout(resolve, 2500));
            continue;
          }
          throw new Error(result.error || "Gemma belum memberi respons.");
        }
        data = result;
        break;
      } catch (error) {
        if (attempt === 0 && error.name === "TypeError") {
          status.textContent = "Koneksi AI terputus sebentar. Mencoba lagi…";
          await new Promise(resolve => setTimeout(resolve, 2000));
          continue;
        }
        throw error;
      }
    }
    if (!data) throw new Error("Gemma belum memberi respons. Data pengukuran tetap tersimpan.");

    status.textContent = data.teks || "Rekomendasi berhasil dibuat.";
    card.classList.remove("recommendation-pending");
    if (data.saved === false && data.message) {
      status.textContent += " " + data.message;
      retryButton.textContent = "Buat ulang rekomendasi";
      retryButton.hidden = false;
    } else {
      retryButton.hidden = true;
    }
  } catch (error) {
    status.textContent = `${error.message} Data pengukuran tetap tersimpan.`;
    retryButton.textContent = "Coba lagi";
    retryButton.hidden = false;
  } finally {
    card.dataset.loading = "false";
    card.setAttribute("aria-busy", "false");
  }
}

document.querySelectorAll("[data-recommendation-generation]").forEach((card) => {
  card.querySelector("[data-recommendation-retry]")
    .addEventListener("click", () => generateRecommendation(card));
  if (card.dataset.auto === "true") generateRecommendation(card);
});
