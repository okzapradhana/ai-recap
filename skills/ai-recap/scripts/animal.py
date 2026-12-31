"""Beat 11 four-axis AI animal DNA scorer and deterministic matcher."""

from __future__ import annotations

from .models import SessionRecord
from .pricing import classify_model_tier

_ANIMAL_METADATA: dict[str, dict[str, str]] = {
    "capybara": {
        "name_en": "Capybara",
        "name_id": "Capybara",
        "title_en": "Chill Guy",
        "title_id": "Si Paling Santai",
        "roast_en": "You skip the ceremony, ship straight from prompt to code, and somehow stay unbothered while builds run.",
        "roast_id": "Kamu skip drama planning, langsung gas dari prompt ke kode, dan tetap kalem walaupun build masih muter.",
    },
    "owl": {
        "name_en": "Barn Owl",
        "name_id": "Burung Hantu",
        "title_en": "Deep Strategist",
        "title_id": "Arsitek Berpikir Panjang",
        "roast_en": "Flagship models, extra-high thinking, and a full spec before line one. You plan like the code owes you rent.",
        "roast_id": "Model flagship, thinking level mentok, dan spec lengkap sebelum satu baris kode. Rapi tapi bikin token nangis.",
    },
    "beaver": {
        "name_en": "Beaver",
        "name_id": "Berang-berang",
        "title_en": "Lean Builder",
        "title_id": "Perancang Hemat Token",
        "roast_en": "You write careful plans and hand them to fast, affordable models. Every token works a full shift.",
        "roast_id": "Planning matang lalu dieksekusi model cepat dan hemat. Tiap token disuruh kerja maksimal.",
    },
    "wolf_pack": {
        "name_en": "Wolf Pack",
        "name_id": "Kawanan Serigala",
        "title_en": "Pack Leader",
        "title_id": "Ketua Regu Paralel",
        "roast_en": "You draft the plan and unleash a coordinated squad of sub-agents to hunt down every file in parallel.",
        "roast_id": "Kamu bikin rencana lalu lepas regu sub-agent paralel buat beresin semua file barengan.",
    },
    "ant_colony": {
        "name_en": "Ant Colony",
        "name_id": "Koloni Semut",
        "title_en": "Colony Swarmer",
        "title_id": "Koloni Semut Swarmer",
        "roast_en": "High thinking plus a full swarm of worker agents marching in lockstep. Your laptop fan knows your name.",
        "roast_id": "Thinking tinggi plus koloni sub-agent kerja serentak tanpa berhenti. Kipas laptopmu sudah hapal jadwal lembur.",
    },
    "honey_badger": {
        "name_en": "Honey Badger",
        "name_id": "Honey Badger",
        "title_en": "Chaos Megacooker",
        "title_id": "Megacooker Tanpa Rem",
        "roast_en": "Zero hesitation, flagship firepower, and heavy parallel execution straight into production. Fearless and slightly unhinged.",
        "roast_id": "Tanpa rem, model flagship, dan eksekusi paralel brutal langsung ke repo. Berani banget, agak bikin deg-degan.",
    },
}

_TIER_WEIGHT = {
    "flagship": 100.0,
    "mid": 50.0,
    "fast": 10.0,
}


def _score_subagent_scale(spawns: int) -> int:
    if spawns <= 0:
        return 0
    if spawns <= 5:
        return round(5 + (spawns - 1) * 5)
    if spawns <= 25:
        return round(30 + (spawns - 6) * (29.0 / 19.0))
    return min(100, round(60 + (spawns - 26) * (40.0 / 74.0)))


def compute_dna_axes(sessions: list[SessionRecord]) -> dict:
    tier_scores: list[float] = []
    tier_counts = {"flagship": 0, "mid": 0, "fast": 0}
    high_thinking_turns = 0
    total_assistant_turns = 0
    planning_sessions = 0
    main_sessions = 0
    subagent_spawns = 0

    for session in sessions:
        subagent_spawns += max(0, session.subagent_spawns)
        for model in session.models_used:
            tier = classify_model_tier(model)
            tier_counts[tier] += 1
            tier_scores.append(_TIER_WEIGHT[tier])

        high_thinking_turns += max(0, session.high_thinking_turns)
        total_assistant_turns += max(0, session.total_assistant_turns)

        if not session.is_subagent_session:
            main_sessions += 1
            if session.has_planning_signal:
                planning_sessions += 1

    model_tier = round(sum(tier_scores) / len(tier_scores)) if tier_scores else 50
    thinking_effort = (
        round((high_thinking_turns / total_assistant_turns) * 100.0)
        if total_assistant_turns > 0
        else 50
    )
    planning_habit = (
        round((planning_sessions / main_sessions) * 100.0)
        if main_sessions > 0
        else 0
    )
    subagent_scale = _score_subagent_scale(subagent_spawns)

    return {
        "model_tier": max(0, min(100, model_tier)),
        "thinking_effort": max(0, min(100, thinking_effort)),
        "planning_habit": max(0, min(100, planning_habit)),
        "subagent_scale": max(0, min(100, subagent_scale)),
        "subagent_spawn_count": subagent_spawns,
        "raw_counts": {
            "flagship_turns": tier_counts["flagship"],
            "mid_turns": tier_counts["mid"],
            "fast_turns": tier_counts["fast"],
            "total_model_turns": len(tier_scores),
            "high_thinking_turns": high_thinking_turns,
            "total_assistant_turns": total_assistant_turns,
            "planning_sessions": planning_sessions,
            "main_sessions": main_sessions,
            "subagent_spawns": subagent_spawns,
        },
    }


def match_animal(axes: dict, rage_share_pct: float = 0.0) -> dict:
    model_tier = axes.get("model_tier", 50)
    thinking_effort = axes.get("thinking_effort", 50)
    planning_habit = axes.get("planning_habit", 0)
    subagent_scale = axes.get("subagent_scale", 0)
    subagent_spawn_count = axes.get("subagent_spawn_count", 0)
    incoming_raw = axes.get("raw_counts") if isinstance(axes.get("raw_counts"), dict) else {}
    raw_counts = {
        "flagship_turns": int(incoming_raw.get("flagship_turns") or 0),
        "mid_turns": int(incoming_raw.get("mid_turns") or 0),
        "fast_turns": int(incoming_raw.get("fast_turns") or 0),
        "total_model_turns": int(incoming_raw.get("total_model_turns") or 0),
        "high_thinking_turns": int(incoming_raw.get("high_thinking_turns") or 0),
        "total_assistant_turns": int(incoming_raw.get("total_assistant_turns") or 0),
        "planning_sessions": int(incoming_raw.get("planning_sessions") or 0),
        "main_sessions": int(incoming_raw.get("main_sessions") or 0),
        "subagent_spawns": int(incoming_raw.get("subagent_spawns", subagent_spawn_count) or 0),
    }

    if subagent_scale >= 60:
        animal = "ant_colony" if planning_habit >= 45 else "honey_badger"
    elif subagent_scale >= 30:
        if planning_habit >= 40:
            animal = "wolf_pack"
        else:
            animal = "honey_badger" if model_tier >= 55 else "capybara"
    else:
        if planning_habit >= 45:
            animal = "owl" if (model_tier >= 55 or thinking_effort >= 60) else "beaver"
        else:
            if model_tier >= 75 and thinking_effort >= 75 and rage_share_pct >= 12.0:
                animal = "honey_badger"
            else:
                animal = "capybara"

    meta = _ANIMAL_METADATA[animal]
    return {
        "animal": animal,
        "name_en": meta["name_en"],
        "name_id": meta["name_id"],
        "title_en": meta["title_en"],
        "title_id": meta["title_id"],
        "roast_en": meta["roast_en"],
        "roast_id": meta["roast_id"],
        "axes": {
            "model_tier": model_tier,
            "thinking_effort": thinking_effort,
            "planning_habit": planning_habit,
            "subagent_scale": subagent_scale,
        },
        "raw_counts": raw_counts,
        "subagent_spawn_count": subagent_spawn_count,
        "plate_file": f"beat_11_profile_{animal}.png",
        "audio_file": f"{animal}.wav",
    }
