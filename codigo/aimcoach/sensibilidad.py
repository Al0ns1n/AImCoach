"""¿Te va bien la sensibilidad? La demo no guarda tu sensibilidad ni tus DPI, pero sí cómo mueves la mira:
si te pasas mucho del objetivo o la mira tiembla al ajustar, va alta; si te quedas corto y necesitas
otro empujón, va baja. El valor concreto se calcula en el informe con tu sensibilidad y tus DPI."""
from __future__ import annotations


def _redondea5(x: float) -> int:
    return int(max(5, min(15, round(x / 5) * 5)))


def recomendar(M: dict) -> dict:
    n = int(M.get("flicks_n") or 0)
    over = M.get("overshoot_pct")
    under = M.get("undershoot_pct")
    shaky = M.get("settle_shaky_pct")
    over = float(over) if over is not None else None
    under = float(under) if under is not None else None
    shaky = float(shaky) if shaky is not None else None
    out = dict(n=n, over=over, under=under, shaky=shaky, peak=M.get("flick_peak_big_dps") or M.get("flick_peak_dps"),
               verdict="pocos", pct=0, confidence=None, reasons=[])
    if n < 15 or over is None or under is None:
        out["reasons"] = [f"Solo hay {n} flicks en estas demos; hacen falta al menos 15 para recomendar un cambio. "
                          "Analiza más partidas a la vez."]
        return out
    out["confidence"] = "alta" if n >= 40 else "media"
    diff = over - under
    sh = shaky or 0
    if over >= 28 and diff >= 8:
        out["verdict"], out["pct"] = "bajar", _redondea5(5 + (over - 28) * 0.5 + (5 if sh >= 20 else 0))
        out["reasons"].append(f"Te pasas del objetivo en el {over:.0f}% de los flicks y te quedas corto solo en el {under:.0f}%: "
                              "la mano llega con demasiada velocidad para esa sensibilidad.")
    elif under >= 28 and -diff >= 8:
        out["verdict"], out["pct"] = "subir", _redondea5(5 + (under - 28) * 0.5)
        out["reasons"].append(f"Te quedas corto en el {under:.0f}% de los flicks y necesitas un segundo movimiento; "
                              f"te pasas solo en el {over:.0f}%: la mira no llega con un solo gesto.")
    elif sh >= 25:
        out["verdict"], out["pct"] = "bajar", 5
        out["reasons"].append(f"La mira tiembla en el ajuste final en el {sh:.0f}% de los disparos: "
                              "con algo menos de sensibilidad el pulso afecta menos.")
    else:
        out["verdict"] = "mantener"
        out["reasons"].append(f"Te pasas en el {over:.0f}% de los flicks y te quedas corto en el {under:.0f}%: "
                              "está equilibrado, así que el problema no es la sensibilidad.")
    if sh >= 20 and out["verdict"] != "subir" and not any("tiembla" in r for r in out["reasons"]):
        out["reasons"].append(f"Además, la mira tiembla al ajustar en el {sh:.0f}% de los disparos.")
    elif sh < 10 and out["verdict"] in ("mantener", "bajar"):
        out["reasons"].append("Al ajustar la mira antes de disparar vas limpio, sin temblar.")
    if out["verdict"] != "mantener" and out["confidence"] == "media":
        out["reasons"].append(f"Con {n} flicks es una tendencia, no una certeza: confírmalo con más partidas.")
    return out
