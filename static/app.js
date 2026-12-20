(() => {
  const state = {
    mode: "video",
    video_codec: "auto",
    audio_codec: "opus",
    container: "mkv",
    resolution: "best",
  };

  const form = document.getElementById("download-form");
  const urlInput = document.getElementById("url-input");
  const audioLangSelect = document.getElementById("audio-lang");
  const videoOptions = document.getElementById("video-options");
  const audioOptions = document.getElementById("audio-options");
  const submitBtn = document.getElementById("submit-btn");

  const statusBox = document.getElementById("status-box");
  const loadingState = document.getElementById("loading-state");
  const errorState = document.getElementById("error-state");
  const resultState = document.getElementById("result-state");
  const fallbackBanner = document.getElementById("fallback-banner");
  const resultTitle = document.getElementById("result-title");
  const fileDetails = document.getElementById("file-details");
  const downloadLink = document.getElementById("download-link");

  function syncModeUI() {
    if (state.mode === "video") {
      videoOptions.classList.remove("hidden");
      audioOptions.classList.add("hidden");
    } else {
      videoOptions.classList.add("hidden");
      audioOptions.classList.remove("hidden");
    }
  }

  document.querySelectorAll(".pill-group").forEach((group) => {
    const key = group.dataset.group;
    group.addEventListener("click", (e) => {
      const btn = e.target.closest(".pill");
      if (!btn) return;

      group.querySelectorAll(".pill").forEach((el) => el.classList.remove("active"));
      btn.classList.add("active");
      state[key] = btn.dataset.value;

      if (key === "mode") {
        syncModeUI();
      }
    });
  });

  function showLoading() {
    statusBox.classList.remove("hidden");
    loadingState.classList.remove("hidden");
    errorState.classList.add("hidden");
    resultState.classList.add("hidden");
    fallbackBanner.classList.add("hidden");
    submitBtn.disabled = true;
    submitBtn.textContent = "Memproses...";
  }

  function showError(message) {
    statusBox.classList.remove("hidden");
    loadingState.classList.add("hidden");
    resultState.classList.add("hidden");
    errorState.textContent = message;
    errorState.classList.remove("hidden");
    submitBtn.disabled = false;
    submitBtn.textContent = "Mulai Download";
  }

  function addDetail(label, value) {
    if (!value || value === "-") return;
    const item = document.createElement("div");
    item.className = "info-item";

    const dt = document.createElement("dt");
    dt.textContent = label;

    const dd = document.createElement("dd");
    dd.textContent = value;

    item.appendChild(dt);
    item.appendChild(dd);
    fileDetails.appendChild(item);
  }

  function showResult(data) {
    statusBox.classList.remove("hidden");
    loadingState.classList.add("hidden");
    errorState.classList.add("hidden");
    resultState.classList.remove("hidden");
    submitBtn.disabled = false;
    submitBtn.textContent = "Mulai Download";

    if (data.fallback && data.fallback_notice) {
      fallbackBanner.textContent = data.fallback_notice;
      fallbackBanner.classList.remove("hidden");
    } else {
      fallbackBanner.classList.add("hidden");
    }

    const d = data.details || {};
    resultTitle.textContent = d.title || d.filename || "File siap diunduh";

    fileDetails.innerHTML = "";
    addDetail("Format", (d.ext || "").toUpperCase());
    addDetail("Ukuran", d.size);
    addDetail("Durasi", d.duration);

    if (d.mode === "video") {
      addDetail("Resolusi", d.fps ? `${d.resolution} (${d.fps} fps)` : d.resolution);
      addDetail("Codec Video", d.vcodec);
      addDetail("Codec Audio", d.acodec);
    } else {
      addDetail("Codec Audio", d.acodec);
      addDetail("Bitrate", d.abr);
    }

    if (d.language && d.language !== "-") {
      addDetail("Bahasa Audio", d.language.toUpperCase());
    }

    downloadLink.href = data.download_url;
    downloadLink.setAttribute("download", d.filename || "download");
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const url = urlInput.value.trim();
    if (!url) {
      showError("URL YouTube tidak boleh kosong.");
      return;
    }

    const payload = {
      url,
      mode: state.mode,
      codec: state.mode === "video" ? state.video_codec : state.audio_codec,
      container: state.container,
      resolution: state.resolution,
      audio_lang: audioLangSelect.value,
    };

    showLoading();

    try {
      const res = await fetch("/api/download", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });

      const data = await res.json().catch(() => ({}));
      if (!res.ok || !data.ok) {
        showError(data.error || "Terjadi kesalahan saat mengunduh.");
        return;
      }

      showResult(data);
    } catch (err) {
      showError("Tidak dapat terhubung ke server.");
    }
  });

  syncModeUI();
})();
