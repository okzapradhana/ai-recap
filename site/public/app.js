(() => {
  const BEATS = [
    { start: 0.0,  title: "The seed",         weather: "dawn",     weatherLabel: "Dawn mist",      glow: "rgba(151, 206, 232, 0.16)" },
    { start: 3.0,  title: "Dating AI",        weather: "dawn",     weatherLabel: "Early dawn",     glow: "rgba(130, 231, 207, 0.16)" },
    { start: 6.5,  title: "Deep roots",       weather: "dawn",     weatherLabel: "Morning light",  glow: "rgba(130, 231, 207, 0.17)" },
    { start: 10.0, title: "Growth rings",     weather: "noon",     weatherLabel: "Bright morning", glow: "rgba(255, 212, 119, 0.16)" },
    { start: 13.5, title: "Top models",       weather: "noon",     weatherLabel: "High noon",      glow: "rgba(255, 212, 119, 0.20)" },
    { start: 18.0, title: "Top harnesses",    weather: "noon",     weatherLabel: "Sunlit canopy",  glow: "rgba(255, 200, 120, 0.19)" },
    { start: 22.5, title: "Fruit harvest",    weather: "dusk",     weatherLabel: "Golden hour",    glow: "rgba(255, 162, 122, 0.18)" },
    { start: 26.5, title: "Words on repeat",  weather: "dusk",     weatherLabel: "Amber dusk",     glow: "rgba(255, 154, 166, 0.17)" },
    { start: 30.0, title: "Prompt languages", weather: "dusk",     weatherLabel: "Coral twilight", glow: "rgba(255, 140, 128, 0.20)" },
    { start: 34.5, title: "Rage prompts",     weather: "storm",    weatherLabel: "Rage storm",     glow: "rgba(255, 102, 92, 0.26)", storm: true },
    { start: 40.0, title: "API estimate",     weather: "midnight", weatherLabel: "Blue hour",      glow: "rgba(134, 166, 255, 0.20)" },
    { start: 44.0, title: "Your AI animal",   weather: "midnight", weatherLabel: "Moonrise bloom", glow: "rgba(130, 231, 207, 0.22)" },
    { start: 48.0, title: "Full bloom",       weather: "midnight", weatherLabel: "Midnight stars", glow: "rgba(190, 175, 255, 0.20)" },
  ];

  // Computed by Blood 0.0.26 damped-spring simulation (design/site/keycap_blood/main.blood)
  const BLOOD_PRESS = [0.0, 0.5076, 0.9067, 1.0853, 1.1068, 1.0650, 1.0209, 0.9963, 0.9896, 0.9921, 0.9966, 0.9997, 1.0];
  const BLOOD_REBOUND = [1.0, 0.6660, 0.2992, 0.0173, -0.1397, -0.1854, -0.1582, -0.0992, -0.0395, 0.0037, 0.0261, 0.0308, 0.0248, 0.0146, 0.0050, -0.0016, -0.0047, -0.0051, -0.0038, 0.0];
  const BLOOD_GLINT = [0.0, 0.074, 0.259, 0.500, 0.741, 0.914, 0.925, 0.823, 0.693, 0.548, 0.399, 0.257, 0.136, 0.048, 0.0];

  const HERO_WORDS = [
    {
      key: "rage",
      text: "rage prompts",
      holdMs: 2100,
      palette: ["#ffcdc2", "#ff7a5c", "#eb4634", "#b5231b", "#6e1312"],
      edge: "#3d0b0a",
      rimTop: "#ff9b6e",
      rimHi: "#ffe0b2",
      rockA: "#6e4246",
      rockB: "#4e2d33",
      rockC: "#381e24",
    },
    {
      key: "models",
      text: "top models",
      holdMs: 1900,
      palette: ["#fff3c4", "#ffd970", "#f5b038", "#c27416", "#7a440d"],
      edge: "#3d2105",
      rimTop: "#ffe08a",
      rimHi: "#fff7cf",
      rockA: "#705c44",
      rockB: "#544332",
      rockC: "#3d2f22",
    },
    {
      key: "harnesses",
      text: "top harnesses",
      holdMs: 2200,
      palette: ["#dcfff6", "#82ead4", "#3cc7b1", "#188a7c", "#0f4f4a"],
      edge: "#072d2a",
      rimTop: "#7fe6d0",
      rimHi: "#d4fff5",
      rockA: "#4c6368",
      rockB: "#374b52",
      rockC: "#26363c",
    },
    {
      key: "expenses",
      text: "top expenses",
      holdMs: 2000,
      palette: ["#efffd6", "#b8f28a", "#78cc43", "#408a1d", "#224d10"],
      edge: "#122b08",
      rimTop: "#a8e66e",
      rimHi: "#eaffcf",
      rockA: "#586652",
      rockB: "#404d3c",
      rockC: "#2d372a",
    },
    {
      key: "coding",
      text: "AI Coding",
      holdMs: 2600,
      palette: ["#fff5cc", "#ffd977", "#f2b84b", "#3a4d8f", "#1b264f"],
      edge: "#101633",
      rimTop: "#9ab9ff",
      rimHi: "#e3edff",
      rockA: "#5a5e78",
      rockB: "#41455c",
      rockC: "#2d3147",
    },
  ];

  const HARNESS_ICONS = [
    { name: "Claude Code", src: "./assets/icons/claudecode-color.svg", mono: false },
    { name: "Codex",       src: "./assets/icons/codex-color.svg",      mono: false },
    { name: "Antigravity", src: "./assets/icons/antigravity-color.svg",mono: false },
    { name: "Cursor",      src: "./assets/icons/cursor.svg",           mono: true },
    { name: "OpenCode",    src: "./assets/icons/opencode.svg",         mono: true },
    { name: "Gemini CLI",  src: "./assets/icons/geminicli-color.svg",  mono: false },
    { name: "Qwen",        src: "./assets/icons/qwen-color.svg",       mono: false },
  ];

  // Custom 45-degree chamfered Blocky display alphabet (zero curves)
  const BLOCK_GLYPHS = {
    A: ["0,10 1,2 3,0 5,0 7,2 8,10 5.6,10 5.2,7.2 2.8,7.2 2.4,10", "3.1,5 4.9,5 4.5,2.4 3.5,2.4"],
    I: ["0,0 7,0 7,2.2 4.7,2.2 4.7,7.8 7,7.8 7,10 0,10 0,7.8 2.3,7.8 2.3,2.2 0,2.2"],
    C: ["2,0 7,0 8,1.5 8,3 5.5,3 5,2.2 3,2.2 2.3,3 2.3,7 3,7.8 5,7.8 5.5,7 8,7 8,8.5 7,10 2,10 0,8 0,2"],
    a: ["1.5,2.5 6.5,2.5 8,4 8,10 5.7,10 5.7,9.1 4.6,10 1.4,10 0,8.6 0,6.6 1.6,5.2 5.7,5.2 5.7,4.5 2.4,4.5 2,5.1 0.2,4.4", "2.4,7.1 2.4,8.1 5.7,8.1 5.7,6.9"],
    c: ["1.8,2.5 6.6,2.5 7.9,3.9 7.9,5 5.4,5 4.9,4.4 2.9,4.4 2.3,5.1 2.3,7.4 2.9,8.1 4.9,8.1 5.4,7.4 7.9,7.4 7.9,8.6 6.6,10 1.8,10 0,8.2 0,4.3"],
    d: ["5.7,0 8,0 8,10 5.7,10 5.7,9 4.5,10 1.6,10 0,8.4 0,4.1 1.6,2.5 4.5,2.5 5.7,3.5", "2.3,4.8 2.3,7.7 3.1,8.2 5.7,8.2 5.7,4.3 3.1,4.3"],
    e: ["1.6,2.5 6.4,2.5 8,4.1 8,7.1 2.3,7.1 2.3,7.9 3.1,8.4 5.6,8.4 6.2,7.8 8,7.8 7.8,8.7 6.4,10 1.6,10 0,8.4 0,4.1", "2.3,5.3 5.7,5.3 5.7,4.5 4.9,4.1 3.1,4.1 2.3,4.5"],
    g: ["1.6,2.5 4.6,2.5 5.7,3.4 5.7,2.5 8,2.5 8,10.5 6.2,12.2 1.5,12.2 0.2,10.8 2.6,10.2 3.1,10.6 5.1,10.6 5.7,10 5.7,9 4.6,9.8 1.6,9.8 0,8.2 0,4.1", "2.3,4.7 2.3,7.6 3.1,8 5.7,8 5.7,4.3 3.1,4.3"],
    h: ["0,0 2.3,0 2.3,3.5 3.5,2.5 6.4,2.5 8,4.1 8,10 5.7,10 5.7,5 4.9,4.4 2.9,4.4 2.3,5.1 2.3,10 0,10"],
    i: ["0.5,0 2.8,0 2.8,2 0.5,2", "0.5,2.7 2.8,2.7 2.8,10 0.5,10"],
    l: ["0.5,0 2.8,0 2.8,8.2 3.8,8.2 3.8,10 1.5,10 0.5,9"],
    m: ["0,2.5 2.2,2.5 2.2,3.4 3.2,2.5 5.1,2.5 6.1,3.5 7.2,2.5 9.2,2.5 10.6,3.9 10.6,10 8.4,10 8.4,5 7.7,4.4 6.9,4.4 6.4,5 6.4,10 4.2,10 4.2,5 3.5,4.4 2.8,4.4 2.2,5 2.2,10 0,10"],
    n: ["0,2.5 2.3,2.5 2.3,3.5 3.5,2.5 6.4,2.5 8,4.1 8,10 5.7,10 5.7,5 4.9,4.4 2.9,4.4 2.3,5.1 2.3,10 0,10"],
    o: ["1.8,2.5 6.2,2.5 8,4.3 8,8.2 6.2,10 1.8,10 0,8.2 0,4.3", "2.4,4.7 2.4,7.8 3.2,8.2 4.8,8.2 5.6,7.8 5.6,4.7 4.8,4.3 3.2,4.3"],
    p: ["0,2.5 2.3,2.5 2.3,3.5 3.5,2.5 6.4,2.5 8,4.1 8,8.4 6.4,10 3.5,10 2.3,9 2.3,12.2 0,12.2", "2.3,4.7 2.3,7.8 3.2,8.2 5,8.2 5.7,7.7 5.7,4.8 5,4.3 3.2,4.3"],
    r: ["0,2.5 2.3,2.5 2.3,3.7 3.5,2.5 6,2.5 6,4.8 3.5,4.8 2.3,5.9 2.3,10 0,10"],
    s: ["1.5,2.5 6.6,2.5 7.8,3.7 7.8,4.7 5.5,4.7 5,4.1 2.8,4.1 2.3,4.6 2.8,5.2 6.5,5.6 8,7.1 8,8.5 6.5,10 1.4,10 0,8.6 0,7.5 2.4,7.5 2.9,8.2 5.2,8.2 5.7,7.7 5.1,7.1 1.4,6.7 0,5.3 0,4"],
    t: ["1.6,0 3.9,0 3.9,2.5 6,2.5 6,4.4 3.9,4.4 3.9,7.6 4.5,8.1 6.1,8.1 6.1,10 3.1,10 1.6,8.5 1.6,4.4 0,4.4 0,2.5 1.6,2.5"],
    x: ["0,2.5 2.6,2.5 4,4.7 5.4,2.5 8,2.5 5.4,6.2 8.2,10 5.5,10 4,7.6 2.5,10 0,10 2.6,6.2"],
  };

  const ANIMAL_LINES = {
    owl:    ["Hoo, hi there!", "Ready to plan your 2026?", "Deep strategist checking in!"],
    koala:  ["Hi, hanging tight!", "Clinging steady all year!", "Nice to meet you!"],
    monkey: ["Hey, hi from up here!", "Picking repo fruits!", "Ready for your 2026 story?"],
    fox:    ["Hi, welcome to the island!", "All local, zero uploads!", "Yip, glad you stopped by!"],
  };

  const ANIMAL_NOTES = {
    owl:    [523.25, 659.25],
    koala:  [440.00, 523.25],
    monkey: [659.25, 880.00],
    fox:    [587.33, 783.99],
  };

  const COPY_ICON = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="9" y="9" width="13" height="13" rx="2"/><path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1"/></svg>`;
  const CHECK_ICON = `<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path class="check-stroke" d="M20 6L9 17l-5-5"/></svg>`;
  const SUN_ICON = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.93 4.93l1.41 1.41M17.66 17.66l1.41 1.41M2 12h2M20 12h2M4.93 19.07l1.41-1.41M17.66 6.34l1.41-1.41"/></svg>`;
  const MOON_ICON = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>`;
  const BOLT_ICON = `<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></svg>`;
  const RAGE_GUY_MARK = `<span class="bi-badge-rage" aria-hidden="true"><img src="./assets/rage-guy.webp" alt="" width="180" height="199" decoding="async"></span>`;
  const CODING_BADGE_MARK = `<span class="bi-badge-coding" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none"><polygon points="18,2 32,10 34,26 18,34 4,26 2,10" fill="#1a2342" stroke="#ffd97a" stroke-width="1.8"/><polygon points="18,2 32,10 18,18" fill="rgba(255,232,166,0.22)"/><polygon points="2,10 18,18 4,26" fill="rgba(130,170,255,0.14)"/><polyline points="13,13.5 8.5,18 13,22.5" stroke="#ffd97a" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><polyline points="23,13.5 27.5,18 23,22.5" stroke="#ffd97a" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/><line x1="19.5" y1="12.2" x2="16.5" y2="23.8" stroke="#ffd97a" stroke-width="2.5" stroke-linecap="round"/></svg></span>`;
  const MONEY_GEM_MARK = `<span class="bi-badge-money" aria-hidden="true"><svg viewBox="0 0 36 36" fill="none"><polygon points="18,2 30,8 34,18 30,28 18,34 6,28 2,18 6,8" fill="#214216" stroke="#b8f28a" stroke-width="1.8"/><polygon points="18,2 30,8 18,18" fill="#5da834"/><polygon points="6,8 18,2 18,18" fill="#82cf4f"/><polygon points="30,8 34,18 18,18" fill="#468224"/><polygon points="2,18 6,8 18,18" fill="#6ab93c"/><polygon points="18,18 30,28 18,34" fill="#326319"/><text x="18" y="23.5" text-anchor="middle" fill="#f2ffd9" font-family="Geist, sans-serif" font-size="18" font-weight="800">$</text></svg></span>`;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const skyRoot = document.querySelector("[data-sky-root]");
  const lightningEl = document.querySelector("[data-sky-lightning]");
  const glowTarget = document.querySelector("[data-glow-target]");
  const video = document.querySelector("[data-recap-video]");
  const phone = document.querySelector("[data-phone]");
  const headingEl = document.querySelector("[data-beat-heading]");
  const timeEl = document.querySelector("[data-time-readout]");
  const playLabelEl = document.querySelector("[data-play-label]");
  const soundLabelEl = document.querySelector("[data-sound-label]");
  const skyKeyLabelEl = document.querySelector("[data-sky-key-label]");
  const muteKey = document.querySelector('[data-action="mute"]');
  const rail = document.getElementById("beat-rail");
  const heroStage = document.querySelector("[data-hero-stage]");
  const heroReplay = document.querySelector("[data-hero-replay]");

  let audioCtx = null;
  const clickCounts = {};
  const originalVideoSrc = video?.getAttribute("src") || "";
  let blobUrl = null;
  let blobPromise = null;
  let blobApplied = false;
  let pendingBeatIndex = null;
  let pendingClearTimer = null;
  let userPaused = false;

  // Weather mode: "auto" (living weather sync across beats), "midnight", or "noon"
  let skyMode = "auto";
  let lastWeather = "dawn";

  // =========================================================================
  // ANIMAL GREETING CHIMES (KEYCAPS STAY SILENT TO PROTECT VIDEO AUDIO)
  // =========================================================================
  function playHiChirp(key) {
    try {
      const Ctx = window.AudioContext || window.webkitAudioContext;
      if (!Ctx) return;
      if (!audioCtx) audioCtx = new Ctx();
      if (audioCtx.state === "suspended") audioCtx.resume();
      const [f1, f2] = ANIMAL_NOTES[key] || [523.25, 659.25];
      const now = audioCtx.currentTime;
      [f1, f2].forEach((freq, i) => {
        const osc = audioCtx.createOscillator();
        const gain = audioCtx.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(freq, now + i * 0.085);
        gain.gain.setValueAtTime(0.001, now + i * 0.085);
        gain.gain.exponentialRampToValueAtTime(0.08, now + i * 0.085 + 0.02);
        gain.gain.exponentialRampToValueAtTime(0.0008, now + i * 0.085 + 0.22);
        osc.connect(gain);
        gain.connect(audioCtx.destination);
        osc.start(now + i * 0.085);
        osc.stop(now + i * 0.085 + 0.24);
      });
    } catch (_) {}
  }

  function fmtTime(sec) {
    const s = Math.max(0, Math.floor(sec || 0));
    return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
  }

  // =========================================================================
  // BLOOD 0.0.26 SPRING PHYSICS FOR CARVED ISLAND KEYS (HOLD + REBOUND, SILENT)
  // =========================================================================
  const MAX_KEY_TRAVEL = 6.5;

  function setKeyPose(el, yPx, glint) {
    const scale = 1 - (yPx / MAX_KEY_TRAVEL) * 0.024;
    el.style.setProperty("--blood-y", `${yPx.toFixed(2)}px`);
    el.style.setProperty("--blood-s", scale.toFixed(4));
    el.style.setProperty("--blood-glint", glint.toFixed(3));
  }

  function pressKeyDown(el) {
    if (!el || el._keyHeld) return;
    el._keyHeld = true;
    el.setAttribute("data-held", "true");
    if (el._bloodRaf) cancelAnimationFrame(el._bloodRaf);

    if (reducedMotion) {
      setKeyPose(el, MAX_KEY_TRAVEL, 0.2);
      return;
    }

    const start = performance.now();
    const pressMs = 74;

    function tickPress(now) {
      const u = Math.min(1, (now - start) / pressMs);
      const idx = Math.min(BLOOD_PRESS.length - 1, Math.floor(u * (BLOOD_PRESS.length - 1)));
      const y = BLOOD_PRESS[idx] * MAX_KEY_TRAVEL;
      const glint = BLOOD_GLINT[Math.min(BLOOD_GLINT.length - 1, idx)] * 0.36;
      setKeyPose(el, y, glint);

      if (u < 1 && el._keyHeld) {
        el._bloodRaf = requestAnimationFrame(tickPress);
      } else if (el._keyHeld) {
        // Stay cleanly seated at bottom-out while user holds click or key
        setKeyPose(el, MAX_KEY_TRAVEL, 0.14);
        el._bloodRaf = null;
      }
    }
    el._bloodRaf = requestAnimationFrame(tickPress);
  }

  function releaseKeyUp(el) {
    if (!el || !el._keyHeld) return;
    el._keyHeld = false;
    el.removeAttribute("data-held");
    if (el._bloodRaf) cancelAnimationFrame(el._bloodRaf);

    if (reducedMotion) {
      setKeyPose(el, 0, 0);
      return;
    }

    const start = performance.now();
    const reboundMs = 200;

    function tickRebound(now) {
      const u = Math.min(1, (now - start) / reboundMs);
      const idx = Math.min(BLOOD_REBOUND.length - 1, Math.floor(u * (BLOOD_REBOUND.length - 1)));
      const y = BLOOD_REBOUND[idx] * MAX_KEY_TRAVEL;
      const glint = Math.max(0, (1 - u * 2.1) * 0.18);
      setKeyPose(el, y, glint);

      if (u < 1 && !el._keyHeld) {
        el._bloodRaf = requestAnimationFrame(tickRebound);
      } else if (!el._keyHeld) {
        setKeyPose(el, 0, 0);
        el._bloodRaf = null;
      }
    }
    el._bloodRaf = requestAnimationFrame(tickRebound);
  }

  document.querySelectorAll("[data-poly-key]").forEach((btn) => {
    btn.addEventListener("pointerdown", (e) => {
      if (e.button !== 0 && e.pointerType === "mouse") return;
      try {
        btn.setPointerCapture(e.pointerId);
      } catch (_) {}
      pressKeyDown(btn);
    });
    btn.addEventListener("pointerup", () => releaseKeyUp(btn));
    btn.addEventListener("pointercancel", () => releaseKeyUp(btn));
    btn.addEventListener("lostpointercapture", () => releaseKeyUp(btn));
    btn.addEventListener("blur", () => releaseKeyUp(btn));
  });

  // =========================================================================
  // LIVING WEATHER SYNC (SMOOTH 5-PHASE SKY + MANUAL CYCLE OVERRIDE)
  // =========================================================================
  function triggerLightning() {
    if (!lightningEl || reducedMotion) return;
    lightningEl.removeAttribute("data-flash");
    void lightningEl.offsetWidth;
    lightningEl.setAttribute("data-flash", "true");
  }

  function applySkyWeather(beatIdx) {
    if (!skyRoot) return;
    const beat = BEATS[beatIdx] || BEATS[0];
    const activeWeather = skyMode === "auto" ? beat.weather : skyMode;
    const isLight = activeWeather === "dawn" || activeWeather === "noon";
    const isStorm = activeWeather === "storm";

    skyRoot.setAttribute("data-weather", activeWeather);
    skyRoot.setAttribute("data-sky-tone", isLight ? "light" : "dark");

    if (activeWeather === "storm" && lastWeather !== "storm") {
      triggerLightning();
    }
    lastWeather = activeWeather;

    const icon = isStorm ? BOLT_ICON : isLight || activeWeather === "dusk" ? SUN_ICON : MOON_ICON;
    const label =
      skyMode === "auto"
        ? beat.weatherLabel
        : skyMode === "noon"
          ? "Manual: Day"
          : "Manual: Night";

    document.querySelectorAll("[data-sky-icon]").forEach((el) => {
      el.innerHTML = icon;
    });
    document.querySelectorAll("[data-sky-label]").forEach((el) => {
      el.textContent = label;
    });
    document.querySelectorAll(".sky-toggle").forEach((btn) => {
      btn.classList.toggle("sky-toggle--light", isLight);
      btn.classList.toggle("sky-toggle--storm", isStorm);
    });
    if (skyKeyLabelEl) {
      skyKeyLabelEl.textContent =
        skyMode === "auto"
          ? "Live weather"
          : skyMode === "midnight"
            ? "Night locked"
            : "Day locked";
    }
  }

  function cycleSkyMode() {
    if (skyMode === "auto") {
      const currentTone = skyRoot?.getAttribute("data-sky-tone");
      skyMode = currentTone === "light" ? "midnight" : "noon";
    } else if (skyMode === "midnight") {
      skyMode = "noon";
    } else {
      skyMode = "auto";
    }
    syncVideoUI();
  }

  document.querySelectorAll("[data-toggle-sky]").forEach((btn) => {
    btn.addEventListener("click", () => {
      cycleSkyMode();
    });
  });

  // =========================================================================
  // BLOCKY + FLOATING ISLAND KINETIC HEADLINE (STEP 2 PROMOTED BASE)
  // =========================================================================
  let heroTimer = null;

  function blockWidth(ch) {
    if (ch === " ") return 4.2;
    if (ch === "i" || ch === "l") return 3.8;
    if (ch === "m") return 11.4;
    if (ch === "t" || ch === "r") return 6.8;
    if (ch === "I") return 7.6;
    return 8.8;
  }

  function polyToD(pts) {
    return "M" + pts.trim().split(/\s+/).join(" L") + " Z";
  }

  function buildBlockySvg(spec) {
    const scale = 8.4;
    const gap = 1.1;
    let cursor = 1;
    const defs = [];
    const body = [];
    [...spec.text].forEach((ch, idx) => {
      if (ch === " ") {
        cursor += blockWidth(" ");
        return;
      }
      const g = BLOCK_GLYPHS[ch] || BLOCK_GLYPHS[ch.toLowerCase()];
      const w = blockWidth(ch);
      if (g) {
        const d = g.map(polyToD).join(" ");
        const tx = cursor * scale;
        const cid = `blk-${spec.key}-${idx}`;
        defs.push(`<clipPath id="${cid}"><path d="${d}" clip-rule="evenodd"/></clipPath>`);
        body.push(`
          <g transform="translate(${tx.toFixed(1)}, 10) scale(${scale})">
            <g class="bi-glyph-inner" style="--gd:${idx * 28}ms;">
              <path d="${d}" fill="${spec.edge}" fill-rule="evenodd" transform="translate(0.55, 0.72)"/>
              <path d="${d}" fill="${spec.palette[3]}" fill-rule="evenodd" transform="translate(0.28, 0.36)"/>
              <g clip-path="url(#${cid})">
                <rect x="-1" y="-1" width="13" height="15" fill="${spec.palette[2]}"/>
                <polygon points="-1,-1 12,-1 -1,9" fill="${spec.palette[0]}"/>
                <polygon points="-1,9 12,-1 12,5 -1,13" fill="${spec.palette[1]}" opacity="0.88"/>
                <polygon points="0,12 12,5 12,15 0,15" fill="${spec.palette[3]}" opacity="0.65"/>
              </g>
              <path d="${d}" fill="none" stroke="${spec.edge}" stroke-width="0.28" stroke-linejoin="bevel"/>
            </g>
          </g>`);
      }
      cursor += w + gap;
    });
    const W = Math.ceil((cursor + 1.2) * scale);
    return `<svg class="bi-svg-text" viewBox="0 0 ${W} 126" aria-hidden="true"><defs>${defs.join("")}</defs>${body.join("")}</svg>`;
  }

  function buildIslandSlab(spec) {
    return `<svg class="bi-slab" viewBox="0 0 380 48" preserveAspectRatio="none" aria-hidden="true">
      <polygon points="10,6 370,6 352,18 28,18" fill="${spec.rimTop}"/>
      <polygon points="10,6 132,6 154,18 28,18" fill="${spec.rimHi}" opacity="0.52"/>
      <polygon points="28,18 118,18 96,42" fill="${spec.rockA}"/>
      <polygon points="118,18 198,18 182,46 96,42" fill="${spec.rockB}"/>
      <polygon points="198,18 286,18 256,42 182,46" fill="${spec.rockC}"/>
      <polygon points="286,18 352,18 310,38 256,42" fill="${spec.rockA}"/>
      <polygon points="118,18 182,46 136,44" fill="${spec.edge}" opacity="0.32"/>
    </svg>`;
  }

  function renderHeroWord(spec) {
    if (!heroStage) return;
    heroReplay?.setAttribute("aria-label", `Your 2026 in ${spec.text}`);
    const badge = spec.key === "coding" ? CODING_BADGE_MARK : spec.key === "expenses" ? MONEY_GEM_MARK : spec.key === "rage" ? RAGE_GUY_MARK : "";
    heroStage.innerHTML = `<span class="bi-assembly" data-phrase="${spec.key}"><span class="bi-bob"><span class="bi-word-anchor">${buildBlockySvg(spec)}${badge}</span>${buildIslandSlab(spec)}<span class="bi-shadow" aria-hidden="true"></span></span></span>`;
  }

  function runHeroBurst() {
    clearTimeout(heroTimer);
    if (!heroStage) return;
    if (reducedMotion) {
      renderHeroWord(HERO_WORDS[HERO_WORDS.length - 1]);
      return;
    }
    let step = 0;
    function nextStep() {
      const spec = HERO_WORDS[step];
      renderHeroWord(spec);
      step = (step + 1) % HERO_WORDS.length;
      heroTimer = setTimeout(nextStep, spec.holdMs);
    }
    nextStep();
  }

  heroReplay?.addEventListener("click", runHeroBurst);
  renderHeroWord(HERO_WORDS[HERO_WORDS.length - 1]);
  if (!reducedMotion) {
    heroTimer = setTimeout(runHeroBurst, 420);
  }

  // =========================================================================
  // PERCHED ANIMAL CLICK-TO-SAY-HI INTERACTION
  // =========================================================================
  document.querySelectorAll("[data-animal]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const key = btn.getAttribute("data-animal");
      const lines = ANIMAL_LINES[key] || ["Hi there!"];
      const count = clickCounts[key] || 0;
      clickCounts[key] = count + 1;

      const bubble = btn.querySelector(".hi-bubble");
      if (bubble) bubble.textContent = lines[count % lines.length];

      btn.removeAttribute("data-waving");
      void btn.offsetWidth;
      btn.setAttribute("data-waving", "true");
      btn.setAttribute("data-saying", "true");

      playHiChirp(key);

      clearTimeout(btn._waveTimer);
      clearTimeout(btn._sayTimer);
      btn._waveTimer = setTimeout(() => btn.removeAttribute("data-waving"), 480);
      btn._sayTimer = setTimeout(() => btn.removeAttribute("data-saying"), 2300);
    });
  });

  // =========================================================================
  // 13-SEGMENT BEAT RAIL & BULLETPROOF VIDEO SEEKING
  // =========================================================================
  const segs = [];
  if (rail) {
    BEATS.forEach((b, idx) => {
      const seg = document.createElement("button");
      seg.type = "button";
      seg.className = "beat-seg";
      seg.setAttribute("data-beat-jump", String(idx));
      if (b.storm) seg.setAttribute("data-storm", "true");
      const num = String(idx + 1).padStart(2, "0");
      seg.setAttribute("aria-label", `Beat ${num}: ${b.title}`);
      seg.title = `${num} ${b.title}`;
      seg.innerHTML = "<span></span>";
      seg.addEventListener("click", () => seekBeat(idx));
      rail.appendChild(seg);
      segs.push(seg);
    });
  }

  function beatTargetTime(idx) {
    return BEATS[idx].start + 0.02;
  }

  function getBeatIndex(t) {
    let idx = 0;
    for (let i = 0; i < BEATS.length; i++) {
      if (t + 0.04 >= BEATS[i].start) idx = i;
    }
    return idx;
  }

  function isSeekableTo(targetTime) {
    if (!video || video.readyState < 1) return false;
    const ranges = video.seekable;
    if (!ranges || ranges.length === 0) return false;
    for (let i = 0; i < ranges.length; i++) {
      if (targetTime >= ranges.start(i) - 0.05 && targetTime <= ranges.end(i) + 0.05) {
        return true;
      }
    }
    return false;
  }

  function isFullySeekable() {
    if (!video || video.readyState < 1 || !video.seekable || video.seekable.length === 0) {
      return false;
    }
    const lastEnd = video.seekable.end(video.seekable.length - 1);
    return lastEnd >= BEATS[BEATS.length - 1].start;
  }

  function ensureBlobUrl() {
    if (blobUrl) return Promise.resolve(blobUrl);
    if (!blobPromise && originalVideoSrc) {
      blobPromise = fetch(originalVideoSrc)
        .then((res) => {
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          return res.blob();
        })
        .then((blob) => {
          blobUrl = URL.createObjectURL(blob);
          return blobUrl;
        })
        .catch(() => {
          blobPromise = null;
          return null;
        });
    }
    return blobPromise || Promise.resolve(null);
  }

  function upgradeToBlob() {
    if (!video || blobApplied) return Promise.resolve(false);
    return ensureBlobUrl().then((url) => {
      if (!url || blobApplied) return blobApplied;
      const wasMuted = video.muted;
      const shouldPlay = !userPaused;
      const fallbackTime = video.currentTime || 0;
      blobApplied = true;

      const onReady = () => {
        const target = pendingBeatIndex !== null ? beatTargetTime(pendingBeatIndex) : fallbackTime;
        video.muted = wasMuted;
        try {
          video.currentTime = target;
        } catch (_) {}
        if (shouldPlay) video.play().catch(() => {});
        syncVideoUI();
      };

      video.addEventListener("loadedmetadata", onReady, { once: true });
      video.src = url;
      video.load();
      return true;
    });
  }

  function syncVideoUI() {
    if (!video) return;
    const liveTime = video.currentTime || 0;
    const idx = pendingBeatIndex !== null ? pendingBeatIndex : getBeatIndex(liveTime);
    const displayTime = pendingBeatIndex !== null ? BEATS[idx].start : liveTime;
    const b = BEATS[idx];
    const num = String(idx + 1).padStart(2, "0");

    if (headingEl) headingEl.textContent = `${num} / 13 ${b.title}`;
    if (timeEl) timeEl.textContent = `${fmtTime(displayTime)} / 00:53`;
    if (glowTarget) glowTarget.style.setProperty("--beat-glow", b.glow);
    if (phone) phone.setAttribute("data-paused", video.paused ? "true" : "false");
    if (playLabelEl) playLabelEl.textContent = video.paused ? "Paused / Press Space" : "Playing / Press Space";
    if (soundLabelEl) soundLabelEl.textContent = video.muted ? "Sound off" : "Sound on";
    if (muteKey) muteKey.setAttribute("data-active-state", video.muted ? "false" : "true");

    segs.forEach((seg, j) => {
      seg.setAttribute("data-past", j < idx ? "true" : "false");
      seg.setAttribute("data-current", j === idx ? "true" : "false");
    });

    applySkyWeather(idx);
  }

  function applyPendingSeek() {
    if (!video || pendingBeatIndex === null) return;
    const targetIdx = pendingBeatIndex;
    const targetTime = beatTargetTime(targetIdx);

    if (video.readyState < 1) return;

    if (!blobApplied && !isSeekableTo(targetTime)) {
      upgradeToBlob();
      return;
    }

    try {
      video.currentTime = targetTime;
    } catch (_) {
      if (!blobApplied) upgradeToBlob();
      return;
    }

    if (!blobApplied && targetTime > 0.5 && (video.currentTime || 0) < 0.25) {
      upgradeToBlob();
      return;
    }

    if (!userPaused && video.paused) {
      video.play().catch(() => {});
    }
  }

  function seekBeat(idx) {
    if (!video) return;
    const clamped = Math.max(0, Math.min(BEATS.length - 1, idx));
    pendingBeatIndex = clamped;
    userPaused = false;
    clearTimeout(pendingClearTimer);
    pendingClearTimer = setTimeout(() => {
      if (video && !video.seeking && (blobApplied || isFullySeekable())) {
        pendingBeatIndex = null;
        syncVideoUI();
      }
    }, 900);

    syncVideoUI();
    applyPendingSeek();
  }

  function runAction(action) {
    if (action === "sky") {
      cycleSkyMode();
      return;
    }
    if (!video) return;
    const idx = pendingBeatIndex !== null ? pendingBeatIndex : getBeatIndex(video.currentTime || 0);
    if (action === "prev") {
      const target =
        pendingBeatIndex !== null
          ? Math.max(0, idx - 1)
          : (video.currentTime - BEATS[idx].start) > 1.1
            ? idx
            : Math.max(0, idx - 1);
      seekBeat(target);
    } else if (action === "next") {
      seekBeat(Math.min(BEATS.length - 1, idx + 1));
    } else if (action === "toggle") {
      if (video.paused) {
        userPaused = false;
        video.play().catch(() => {});
      } else {
        userPaused = true;
        video.pause();
      }
      syncVideoUI();
    } else if (action === "mute") {
      video.muted = !video.muted;
      if (!video.muted && video.paused) {
        userPaused = false;
        video.play().catch(() => {});
      }
      syncVideoUI();
    } else if (action === "replay") {
      userPaused = false;
      seekBeat(0);
    }
  }

  document.querySelectorAll("[data-action]").forEach((btn) => {
    btn.addEventListener("click", () => runAction(btn.getAttribute("data-action")));
  });

  video?.addEventListener("click", () => runAction("toggle"));
  video?.addEventListener("loadedmetadata", () => {
    if (!blobApplied && !isFullySeekable()) {
      upgradeToBlob();
    } else if (pendingBeatIndex !== null) {
      applyPendingSeek();
    }
    syncVideoUI();
  });
  video?.addEventListener("seeked", () => {
    if (pendingBeatIndex !== null) {
      const expected = beatTargetTime(pendingBeatIndex);
      if (Math.abs((video.currentTime || 0) - expected) < 0.45) {
        pendingBeatIndex = null;
        clearTimeout(pendingClearTimer);
      } else if (!blobApplied && expected > 0.5 && (video.currentTime || 0) < 0.25) {
        upgradeToBlob();
      }
    }
    syncVideoUI();
  });
  video?.addEventListener("timeupdate", syncVideoUI);
  video?.addEventListener("play", syncVideoUI);
  video?.addEventListener("pause", syncVideoUI);
  video?.addEventListener("volumechange", syncVideoUI);
  if (video && video.readyState >= 1 && !blobApplied && !isFullySeekable()) {
    upgradeToBlob();
  }

  function startAutoplay() {
    if (!video || userPaused) return;
    if (video.preload === "none") video.preload = "metadata";
    video.play().catch(() => {});
  }

  if (document.readyState === "complete") {
    setTimeout(startAutoplay, 120);
  } else {
    window.addEventListener("load", () => setTimeout(startAutoplay, 120), { once: true });
  }

  window.addEventListener("pagehide", () => {
    if (blobUrl) URL.revokeObjectURL(blobUrl);
  });

  // =========================================================================
  // COPY AGENT PROMPT
  // =========================================================================
  async function copyText(text) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      const field = document.createElement("textarea");
      const previousFocus = document.activeElement;
      field.value = text;
      field.style.position = "fixed";
      field.style.opacity = "0";
      document.body.appendChild(field);
      field.select();
      try {
        return document.execCommand("copy");
      } catch {
        return false;
      } finally {
        field.remove();
        previousFocus?.focus();
      }
    }
  }

  const promptBar = document.querySelector("[data-prompt-bar]");
  const promptSweep = promptBar?.querySelector("[data-prompt-sweep]");
  let sweepTimer;
  promptBar?.querySelectorAll("[data-copy-for]").forEach(button => {
    const label = button.querySelector("span").textContent;
    let resetTimer;
    button.addEventListener("click", async () => {
      const text = document.getElementById(button.dataset.copyFor)?.textContent?.trim();
      if (!text) return;
      const copied = await copyText(text);
      const icon = copied ? CHECK_ICON : COPY_ICON;
      button.innerHTML = icon + "<span></span>";
      button.querySelector("span").textContent = copied ? button.dataset.copySuccess : "Copy failed";
      if (!copied) button.removeAttribute("data-copied");
      if (copied) {
        button.setAttribute("data-copied", "true");
        promptBar.setAttribute("data-flash", "true");
        if (promptSweep && !reducedMotion) {
          promptSweep.removeAttribute("data-run");
          void promptSweep.offsetWidth;
          promptSweep.setAttribute("data-run", "true");
        }
        clearTimeout(sweepTimer);
        sweepTimer = setTimeout(() => promptBar.removeAttribute("data-flash"), 2200);
      }
      clearTimeout(resetTimer);
      resetTimer = setTimeout(() => {
        button.removeAttribute("data-copied");
        button.innerHTML = COPY_ICON + "<span></span>";
        button.querySelector("span").textContent = label;
      }, 2200);
    });
  });

  // =========================================================================
  // KEYBOARD CONTROLS WITH HOLD-TO-PRESS & BLOOD REBOUND ON KEYUP
  // =========================================================================
  const KEY_ACTION_MAP = {
    ArrowLeft: "prev",
    ArrowRight: "next",
    Space: "toggle",
    KeyM: "mute",
    KeyR: "replay",
    KeyT: "sky",
  };

  document.addEventListener("keydown", (e) => {
    if (/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable) return;
    if (e.metaKey || e.ctrlKey || e.altKey) return;
    const action = KEY_ACTION_MAP[e.code];
    if (!action) return;

    e.preventDefault();
    const keyEl = document.querySelector(`[data-key="${e.code}"]`);
    if (keyEl) pressKeyDown(keyEl);

    // Avoid firing toggle/mute/sky repeatedly while holding key down; allow prev/next stepping
    if (e.repeat && (action === "toggle" || action === "mute" || action === "sky")) return;
    runAction(action);
  });

  document.addEventListener("keyup", (e) => {
    if (!KEY_ACTION_MAP[e.code]) return;
    const keyEl = document.querySelector(`[data-key="${e.code}"]`);
    if (keyEl) releaseKeyUp(keyEl);
  });

  window.addEventListener("blur", () => {
    document.querySelectorAll("[data-poly-key]").forEach((el) => releaseKeyUp(el));
  });

  // =========================================================================
  // WHAT THE RECAP READS: ATLAS STEPPING STONES + HOVERABLE SAMPLE ARTIFACTS
  // (100% fictional sample data; zero personal logs)
  // =========================================================================
  const chapterTabs = [...document.querySelectorAll("[data-chapter-tab]")];
  const atlasBand = document.querySelector("[data-atlas-band]");
  const atlasArtifact = document.querySelector("[data-atlas-artifact]");
  const atlasBeats = document.querySelector("[data-atlas-beats]");

  // Deterministic 100-day sample heatmap (May 10 to Aug 17, 2026)
  const HEAT_SAMPLE = Array.from({ length: 100 }, (_, i) => {
    const seed = Math.abs(Math.sin((i + 11) * 12.9898) * 43758.5453) % 1;
    const isPeak = i === 67 || i === 82;
    const lvl = isPeak ? 4 : seed < 0.22 ? 0 : seed < 0.48 ? 1 : seed < 0.78 ? 2 : 3;
    const hours = lvl === 0 ? 0 : isPeak ? (8.4 + (i % 3) * 0.7) : +(0.8 + lvl * 1.4 + seed * 0.9).toFixed(1);
    const sessions = lvl === 0 ? 0 : isPeak ? 11 : Math.max(1, Math.round(hours * 1.2));
    const dayIdx = 10 + i;
    const months = [["May", 31], ["Jun", 30], ["Jul", 31], ["Aug", 31]];
    let d = dayIdx, mName = "May";
    for (const [m, len] of months) {
      if (d <= len) { mName = m; break; }
      d -= len;
    }
    return { date: `${mName} ${d}`, lvl, hours, sessions };
  });

  const PODIUM_SAMPLE = [
    { rank: "2", name: "Model B", hours: 48.6, sessions: 94, repo: "sample-cli", h: 72, color: "#a8bfff" },
    { rank: "1", name: "Model A", hours: 76.4, sessions: 142, repo: "sample-web", h: 108, color: "#ffd477" },
    { rank: "3", name: "Model C", hours: 29.2, sessions: 61, repo: "sample-app", h: 52, color: "#82e7cf" },
  ];

  const RAGE_SAMPLE = [
    { phrase: "\"fix it again\"", count: 38, pct: 92, share: "3.1%" },
    { phrase: "\"still broken\"", count: 29, pct: 70, share: "2.4%" },
    { phrase: "\"wrong file\"", count: 21, pct: 52, share: "1.7%" },
    { phrase: "\"undo that\"", count: 14, pct: 35, share: "1.1%" },
  ];

  const COST_SAMPLE = [
    { label: "Flagship", cost: "$912", tokens: "48.2M tokens", dash: 44, offset: 0, color: "#ffd477" },
    { label: "Mid-tier", cost: "$418", tokens: "62.5M tokens", dash: 28, offset: -44, color: "#82e7cf" },
    { label: "Fast", cost: "$126", tokens: "31.0M tokens", dash: 16, offset: -72, color: "#b8f28a" },
  ];

  const ATLAS_CHAPTERS = {
    time: {
      beats: [
        ["Beat 01", "Active tools", "Discovers local harnesses and main session totals."],
        ["Beat 02", "Marathon clock", "Longest single run, active hours, and human prompts."],
        ["Beat 03", "Longest streak", "365-day heatmap with active days and peak hour."],
        ["Beat 04", "Busiest day", "Peak date radial clock with hours and prompts."],
      ],
      mountArtifact(el) {
        el.innerHTML = `<div class="gh-heatmap" tabindex="0" role="group" aria-label="100-day sample coding activity heatmap, use arrow keys or hover to inspect days">${
          HEAT_SAMPLE.map((c, i) => `<span class="gh-cell" data-lvl="${c.lvl}" data-hi="${i}" style="--d:${Math.min(280, (i % 20) * 10 + Math.floor(i / 20) * 14)}ms" aria-hidden="true"></span>`).join("")
        }</div><div class="artifact-readout" data-readout aria-live="polite">Hover any square or use arrow keys for fictional sample day details</div>`;
        const grid = el.querySelector(".gh-heatmap");
        const cells = [...el.querySelectorAll("[data-hi]")];
        const readout = el.querySelector("[data-readout]");
        let activeIdx = -1;
        const showIdx = (idx) => {
          const clamped = Math.max(0, Math.min(HEAT_SAMPLE.length - 1, idx));
          if (activeIdx >= 0 && cells[activeIdx]) cells[activeIdx].classList.remove("is-active");
          activeIdx = clamped;
          cells[activeIdx]?.classList.add("is-active");
          const item = HEAT_SAMPLE[activeIdx];
          readout.textContent = item.hours === 0
            ? `${item.date} (sample): rest day`
            : `${item.date} (sample): ${item.hours} h across ${item.sessions} sessions`;
        };
        cells.forEach((cell, idx) => {
          cell.addEventListener("mouseenter", () => showIdx(idx));
          cell.addEventListener("click", () => showIdx(idx));
        });
        grid?.addEventListener("focus", () => {
          if (activeIdx < 0) showIdx(0);
        });
        grid?.addEventListener("keydown", (e) => {
          const cur = activeIdx < 0 ? 0 : activeIdx;
          if (e.key === "ArrowRight") { e.preventDefault(); showIdx(cur + 1); }
          else if (e.key === "ArrowLeft") { e.preventDefault(); showIdx(cur - 1); }
          else if (e.key === "ArrowDown") { e.preventDefault(); showIdx(cur + 20); }
          else if (e.key === "ArrowUp") { e.preventDefault(); showIdx(cur - 20); }
          else if (e.key === "Home") { e.preventDefault(); showIdx(0); }
          else if (e.key === "End") { e.preventDefault(); showIdx(HEAT_SAMPLE.length - 1); }
        });
      },
    },
    models: {
      beats: [
        ["Beat 05", "Top AI models", "Rising podium ranked by active hours across sessions."],
        ["Beat 06", "Top harnesses", "Compares hours across editors, CLIs, and agents."],
        ["Beat 07", "Busiest repos", "Top three repos plus verified 2026 PRs and MRs."],
      ],
      mountArtifact(el) {
        el.innerHTML = `<div class="harness-strip" role="group" aria-label="Supported coding harnesses">${
          HARNESS_ICONS.map(({ name, src, mono }) => `<span class="harness-chip" data-name="${name}"${mono ? " data-mono-dark" : ""}><img src="${src}" alt="${name}" width="17" height="17"></span>`).join("")
        }</div><div class="pod-chart" role="group" aria-label="Sample model hours podium">${
          PODIUM_SAMPLE.map((p, i) => `<button class="pod-col" type="button" data-pi="${i}"><div class="pod-bar" style="height:${p.h}px;background:${p.color};--d:${i * 60}ms">#${p.rank}</div><span>${p.name}</span></button>`).join("")
        }</div><div class="artifact-readout" data-readout>Hover a podium bar for sample hours and repo</div>`;
        const readout = el.querySelector("[data-readout]");
        el.querySelectorAll("[data-pi]").forEach((btn) => {
          const item = PODIUM_SAMPLE[Number(btn.getAttribute("data-pi"))];
          const show = () => {
            readout.textContent = `${item.name} (sample): ${item.hours} h, ${item.sessions} sessions, top repo ${item.repo}`;
          };
          btn.addEventListener("mouseenter", show);
          btn.addEventListener("focus", show);
        });
      },
    },
    prompts: {
      beats: [
        ["Beat 08", "Words on repeat", "Top five prompt words and favorite recurring phrase."],
        ["Beat 09", "Prompt languages", "Human language split plus per-model breakdown."],
        ["Beat 10", "Rage storm", "Frustrated share, streak, triggers, and quote card."],
      ],
      mountArtifact(el) {
        el.innerHTML = `<div class="rage-board" role="group" aria-label="Sample rage trigger phrases">${
          RAGE_SAMPLE.map((r, i) => `<button class="rage-row" type="button" data-ri="${i}"><span>${r.phrase}</span><span class="rage-meter"><i style="width:${r.pct}%"></i></span><strong>${r.count}x</strong></button>`).join("")
        }</div><div class="artifact-readout" data-readout>Hover a trigger phrase to inspect sample frequency</div>`;
        const readout = el.querySelector("[data-readout]");
        el.querySelectorAll("[data-ri]").forEach((btn) => {
          const item = RAGE_SAMPLE[Number(btn.getAttribute("data-ri"))];
          const show = () => {
            readout.textContent = `${item.phrase} (sample): ${item.count} prompts (${item.share} of year)`;
          };
          btn.addEventListener("mouseenter", show);
          btn.addEventListener("focus", show);
        });
      },
    },
    cost: {
      beats: [
        ["Beat 11", "API cost estimate", "By model or by tool across 35 short-context rates."],
        ["Beat 12", "Coding DNA", "Flagship turns, thinking, planning, and sub-agents."],
        ["Beat 13", "Share pack", "13 PNG cards, beat clips, and full vertical MP4."],
      ],
      mountArtifact(el) {
        el.innerHTML = `<div class="cost-donut-wrap">
          <svg class="cost-donut-svg" viewBox="0 0 100 100" aria-label="Sample API cost breakdown">
            <circle cx="50" cy="50" r="34" fill="none" stroke="rgba(255,255,255,0.1)" stroke-width="11"/>
            ${COST_SAMPLE.map((s, i) => `<circle class="cost-slice" tabindex="0" data-ci="${i}" cx="50" cy="50" r="34" fill="none" stroke="${s.color}" stroke-width="11" stroke-dasharray="${s.dash * 2.136} 214" stroke-dashoffset="${s.offset * 2.136}" transform="rotate(-90 50 50)"/>`).join("")}
            <text x="50" y="48" text-anchor="middle" fill="#fff9f1" font-family="Geist Mono,monospace" font-size="11" font-weight="700" data-donut-val>$1,456</text>
            <text x="50" y="61" text-anchor="middle" fill="rgba(235,238,248,0.65)" font-family="Geist Mono,monospace" font-size="7" data-donut-lbl>SAMPLE EST.</text>
          </svg>
          <div class="cost-legend">${
            COST_SAMPLE.map((s, i) => `<button class="cost-legend-btn" type="button" data-ci="${i}"><span class="cost-swatch" style="background:${s.color};"></span><span>${s.label}: ${s.cost}</span></button>`).join("")
          }</div>
        </div><div class="artifact-readout" data-readout>Hover any slice or tier for fictional token share</div>`;
        const readout = el.querySelector("[data-readout]");
        const val = el.querySelector("[data-donut-val]");
        const lbl = el.querySelector("[data-donut-lbl]");
        el.querySelectorAll("[data-ci]").forEach((node) => {
          const item = COST_SAMPLE[Number(node.getAttribute("data-ci"))];
          const show = () => {
            val.textContent = item.cost;
            lbl.textContent = item.label.toUpperCase();
            readout.textContent = `${item.label} (sample): ${item.cost} across ${item.tokens}`;
          };
          node.addEventListener("mouseenter", show);
          node.addEventListener("focus", show);
        });
      },
    },
  };

  function selectChapter(key) {
    const ch = ATLAS_CHAPTERS[key];
    if (!ch) return;
    chapterTabs.forEach((tab) => {
      const active = tab.getAttribute("data-chapter-tab") === key;
      tab.setAttribute("aria-selected", active ? "true" : "false");
      if (active && atlasBand) atlasBand.setAttribute("aria-labelledby", tab.id);
    });
    if (atlasBeats) {
      atlasBeats.innerHTML = ch.beats.map((b) => `<div class="atlas-beat-line"><small>${b[0]}</small><strong>${b[1]}</strong><p>${b[2]}</p></div>`).join("");
    }
    if (atlasArtifact) ch.mountArtifact(atlasArtifact);
  }

  chapterTabs.forEach((tab) => {
    tab.addEventListener("click", () => selectChapter(tab.getAttribute("data-chapter-tab")));
  });

  // =========================================================================
  // YOUR CODING ANIMAL: FLOATING ROCK PEDESTAL + REAL ENGINE CUTOUTS
  // (Exact metadata & axes from skills/ai-recap/scripts/animal.py)
  // =========================================================================
  const ANIMAL_PROFILES = {
    capybara: {
      name: "Capybara",
      title: "Chill Guy",
      img: "./assets/animals/capybara.webp",
      roast: "You skip the ceremony, ship straight from prompt to code, and somehow stay unbothered while builds run.",
      scores: { tier: "Mid", think: "Light", plan: "Minimal", agents: "Solo" },
      axes: [52, 34, 24, 14],
      color: "#82e7cf",
    },
    owl: {
      name: "Barn Owl",
      title: "Deep Strategist",
      img: "./assets/animals/owl.webp",
      roast: "Flagship models, extra-high thinking, and a full spec before line one. You plan like the code owes you rent.",
      scores: { tier: "Flagship", think: "High", plan: "Heavy", agents: "Solo" },
      axes: [92, 88, 86, 18],
      color: "#ffd477",
    },
    beaver: {
      name: "Beaver",
      title: "Lean Builder",
      img: "./assets/animals/beaver.webp",
      roast: "You write careful plans and hand them to fast, affordable models. Every token works a full shift.",
      scores: { tier: "Fast", think: "Focused", plan: "Heavy", agents: "Solo" },
      axes: [30, 56, 84, 16],
      color: "#f2b86e",
    },
    wolf_pack: {
      name: "Wolf Pack",
      title: "Pack Leader",
      img: "./assets/animals/wolf_pack.webp",
      roast: "You draft the plan and unleash a coordinated squad of sub-agents to hunt down every file in parallel.",
      scores: { tier: "Balanced", think: "Steady", plan: "Strong", agents: "Squad" },
      axes: [68, 62, 72, 54],
      color: "#a8bfff",
    },
    ant_colony: {
      name: "Ant Colony",
      title: "Colony Swarmer",
      img: "./assets/animals/ant_colony.webp",
      roast: "High thinking plus a full swarm of worker agents marching in lockstep. Your laptop fan knows your name.",
      scores: { tier: "Mid-High", think: "High", plan: "Strong", agents: "Swarm" },
      axes: [74, 82, 78, 96],
      color: "#ff9b7a",
    },
    honey_badger: {
      name: "Honey Badger",
      title: "Chaos Megacooker",
      img: "./assets/animals/honey_badger.webp",
      roast: "Zero hesitation, flagship firepower, and heavy parallel execution straight into production. Fearless and slightly unhinged.",
      scores: { tier: "Flagship", think: "Max", plan: "Low", agents: "Heavy" },
      axes: [96, 92, 22, 88],
      color: "#ff6b57",
    },
  };

  const animalTabs = [...document.querySelectorAll("[data-animal-tab]")];
  const animalImg = document.querySelector("[data-animal-img]");
  const rockRim = document.querySelector("[data-rock-rim]");
  const animalTitle = document.querySelector("[data-animal-title]");
  const animalName = document.querySelector("[data-animal-name]");
  const animalRoast = document.querySelector("[data-animal-roast]");
  const radarPoly = document.querySelector("[data-radar-poly]");
  const scoreTier = document.querySelector("[data-score-tier]");
  const scoreThink = document.querySelector("[data-score-think]");
  const scorePlan = document.querySelector("[data-score-plan]");
  const scoreAgents = document.querySelector("[data-score-agents]");
  const fillTier = document.querySelector("[data-fill-tier]");
  const fillThink = document.querySelector("[data-fill-think]");
  const fillPlan = document.querySelector("[data-fill-plan]");
  const fillAgents = document.querySelector("[data-fill-agents]");

  let currentAnimalKey = "capybara";
  let currentAxes = [...ANIMAL_PROFILES.capybara.axes];
  let radarRaf = null;
  let activeClone = null;
  const animalRock = document.querySelector("[data-animal-rock]");

  function radarPoints(axes) {
    const [tier, think, plan, agents] = axes;
    const r = (v) => 12 + (Math.max(0, Math.min(100, v)) / 100) * 52;
    return `90,${(90 - r(tier)).toFixed(1)} ${(90 + r(think)).toFixed(1)},90 90,${(90 + r(plan)).toFixed(1)} ${(90 - r(agents)).toFixed(1)},90`;
  }

  function animateRadar(toAxes, color) {
    if (!radarPoly) return;
    if (radarRaf) cancelAnimationFrame(radarRaf);
    const fromAxes = [...currentAxes];
    const dur = 560;
    const t0 = performance.now();
    radarPoly.setAttribute("stroke", color);
    radarPoly.setAttribute("fill", `${color}38`);
    if (reducedMotion) {
      currentAxes = [...toAxes];
      radarPoly.setAttribute("points", radarPoints(toAxes));
      return;
    }
    function tick(now) {
      const u = Math.min(1, (now - t0) / dur);
      const e = 1 + 0.14 * Math.sin(u * Math.PI) * (1 - u) - Math.pow(1 - u, 3);
      currentAxes = fromAxes.map((a, i) => a + (toAxes[i] - a) * e);
      radarPoly.setAttribute("points", radarPoints(currentAxes));
      if (u < 1) radarRaf = requestAnimationFrame(tick);
      else currentAxes = [...toAxes];
    }
    radarRaf = requestAnimationFrame(tick);
  }

  function selectAnimal(key, discBtn = null) {
    const p = ANIMAL_PROFILES[key];
    if (!p) return;
    const animateJump = Boolean(discBtn && key !== currentAnimalKey && !reducedMotion);
    currentAnimalKey = key;

    animalTabs.forEach((tab) => {
      tab.setAttribute("aria-selected", tab.getAttribute("data-animal-tab") === key ? "true" : "false");
    });

    if (activeClone) {
      activeClone.remove();
      activeClone = null;
      if (animalImg) animalImg.style.opacity = "1";
    }

    const fromRect = animateJump ? discBtn.getBoundingClientRect() : null;
    const toRect = animateJump && animalImg ? animalImg.getBoundingClientRect() : null;

    if (animalImg) {
      animalImg.src = p.img;
      animalImg.alt = p.name;
    }
    if (rockRim) rockRim.setAttribute("fill", p.color);
    if (animalTitle) {
      animalTitle.textContent = p.title;
      animalTitle.style.color = p.color;
    }
    if (animalName) animalName.textContent = p.name;
    if (animalRoast) animalRoast.textContent = p.roast;
    if (scoreTier) scoreTier.textContent = p.scores.tier;
    if (scoreThink) scoreThink.textContent = p.scores.think;
    if (scorePlan) scorePlan.textContent = p.scores.plan;
    if (scoreAgents) scoreAgents.textContent = p.scores.agents;
    const fills = [fillTier, fillThink, fillPlan, fillAgents];
    fills.forEach((f, i) => {
      if (!f) return;
      f.style.width = `${p.axes[i]}%`;
      f.style.background = p.color;
    });
    animateRadar(p.axes, p.color);

    if (animateJump && fromRect && toRect && animalImg) {
      const clone = document.createElement("img");
      clone.src = p.img;
      clone.className = "flying-animal";
      clone.style.left = `${toRect.left + window.scrollX}px`;
      clone.style.top = `${toRect.top + window.scrollY}px`;
      clone.style.width = `${toRect.width}px`;
      clone.style.height = `${toRect.height}px`;
      document.body.appendChild(clone);
      activeClone = clone;
      animalImg.style.opacity = "0";

      const dx = (fromRect.left + fromRect.width / 2) - (toRect.left + toRect.width / 2);
      const dy = (fromRect.top + fromRect.height / 2) - (toRect.top + toRect.height / 2);
      const s = Math.max(0.18, fromRect.width / toRect.width);
      const anim = clone.animate([
        { transform: `translate(${dx}px, ${dy}px) scale(${s})`, opacity: 0.9 },
        { transform: `translate(${dx * 0.42}px, ${dy * 0.35 - 92}px) scale(0.85) rotate(${dx > 0 ? -7 : 7}deg)`, opacity: 1, offset: 0.48 },
        { transform: "translate(0px, 0px) scale(1)", opacity: 1 },
      ], { duration: 620, easing: "cubic-bezier(0.22, 1.18, 0.36, 1)", fill: "forwards" });

      anim.onfinish = () => {
        clone.remove();
        if (activeClone === clone) activeClone = null;
        animalImg.style.opacity = "1";
        animalRock?.animate([
          { transform: "translateY(0px)" },
          { transform: "translateY(8px) scaleY(0.96)", offset: 0.32 },
          { transform: "translateY(-3px)", offset: 0.72 },
          { transform: "translateY(0px)" },
        ], { duration: 360, easing: "cubic-bezier(0.22, 1.28, 0.36, 1)" });
        animalImg.animate([
          { transform: "scale(1.13, 0.87)" },
          { transform: "scale(0.955, 1.05)", offset: 0.52 },
          { transform: "scale(1, 1)" },
        ], { duration: 300, easing: "cubic-bezier(0.22, 1.32, 0.36, 1)" });
      };
    }
  }

  animalTabs.forEach((tab) => {
    tab.addEventListener("click", () => selectAnimal(tab.getAttribute("data-animal-tab"), tab));
  });

  selectChapter("time");
  selectAnimal("capybara");
  syncVideoUI();

  // Horizon parallax: the far range lags behind the page more than the near
  // range, so the Blood-modelled mountains read as layered depth on scroll.
  const horizonRoot = document.querySelector(".canopy-sky");
  if (horizonRoot && !reducedMotion) {
    let horizonRaf = 0;
    const HORIZON_RANGE = 640;
    const applyHorizonDrift = () => {
      horizonRaf = 0;
      const y = Math.min(Math.max(window.scrollY, 0), HORIZON_RANGE);
      horizonRoot.style.setProperty("--horizon-drift-far", `${(y * 0.18).toFixed(1)}px`);
      horizonRoot.style.setProperty("--horizon-drift", `${(y * 0.07).toFixed(1)}px`);
    };
    window.addEventListener("scroll", () => {
      if (!horizonRaf) horizonRaf = requestAnimationFrame(applyHorizonDrift);
    }, { passive: true });
    applyHorizonDrift();
  }
})();
