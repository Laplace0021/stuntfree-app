(() => {
  const dialog = document.querySelector("#reminder");
  const form = dialog.querySelector("form");
  const phone = form.querySelector("#wa-phone");
  const kind = form.querySelector("#wa-kind");
  const day = form.querySelector("#wa-day");
  const date = form.querySelector("#wa-date");
  const time = form.querySelector("#wa-hour");
  const message = form.querySelector("#reminder-text");
  const when = form.querySelector("#wa-when");
  const error = form.querySelector("#wa-error");
  const opener = document.querySelector('[data-dialog-open="reminder"]');
  const status = document.querySelector("#wa-status");
  const remove = document.querySelector("#wa-remove");
  let saved = null;

  function update() {
    const frequency = form.elements.repeat.value;
    day.parentElement.hidden = frequency !== "weekly";
    date.parentElement.hidden = frequency !== "monthly";
    form.querySelector("#wa-short-month").hidden = frequency !== "monthly" || Number(date.value) < 29;
    const schedule = {
      daily: "Setiap hari",
      weekly: "Setiap " + day.value,
      monthly: "Setiap tanggal " + date.value
    };
    when.textContent = schedule[frequency] + " · " + (time.value || "Pilih jam") + " waktu lokal";
    message.textContent = "Halo, Ayah/Bunda! " + (kind.value === "food"
      ? "Yuk, cek menu hari ini untuk " + message.dataset.child + " di StunFree."
      : "Jangan lupa ukur dan catat tinggi serta berat badan " + message.dataset.child + " di StunFree.");
    const normalized = phone.value.replace(/[\s()-]/g, "").replace(/^0/, "+62").replace(/^62/, "+62");
    phone.setCustomValidity(phone.value && !/^\+628[1-9]\d{7,10}$/.test(normalized) ? error.textContent : "");
    if (phone.validity.valid) {
      error.hidden = true;
      phone.removeAttribute("aria-invalid");
    }
  }

  phone.addEventListener("invalid", () => {
    error.hidden = false;
    phone.setAttribute("aria-invalid", "true");
  });
  kind.addEventListener("change", () => {
    form.elements.repeat.value = kind.value === "growth" ? "monthly" : "daily";
    update();
  });
  form.addEventListener("input", update);
  opener.addEventListener("click", () => {
    form.reset();
    if (saved) {
      phone.value = saved.number;
      kind.value = saved.kind;
      form.elements.repeat.value = saved.frequency;
      day.value = saved.day;
      date.value = saved.date;
      time.value = saved.time;
    }
    update();
    error.hidden = true;
    phone.removeAttribute("aria-invalid");
    form.scrollTop = 0;
  });
  form.addEventListener("submit", event => {
    event.preventDefault();
    saved = {number: phone.value, kind: kind.value, frequency: form.elements.repeat.value,
      day: day.value, date: date.value, time: time.value};
    status.textContent = "Simulasi · " + kind.selectedOptions[0].textContent + " · •••• " +
      phone.value.replace(/\D/g, "").slice(-4) + " · " + when.textContent + ". Pesan tidak dikirim.";
    opener.textContent = "Ubah simulasi";
    remove.hidden = false;
    dialog.close();
  });
  remove.addEventListener("click", () => {
    saved = null;
    form.reset();
    status.textContent = "Simulasi dihapus. Tidak ada pesan yang dikirim.";
    opener.textContent = "Coba simulasi";
    remove.hidden = true;
    opener.focus();
  });
})();
