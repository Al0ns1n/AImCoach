"""Diagnóstico: convierte las métricas en fallos concretos, ejercicios y una rutina."""
from __future__ import annotations

from dataclasses import dataclass, field

CM = 2.54  # 1 unidad de Source ≈ 2,54 cm


@dataclass
class Drill:
    name: str
    minutes: int
    how: str


@dataclass
class Issue:
    key: str
    title: str
    severity: float           # 0–100
    evidence: str
    why: str
    fixes: list[str]
    drills: list[Drill]
    moment_kinds: list[str] = field(default_factory=list)
    category: str = "Aim"

    @property
    def level(self):
        return "alta" if self.severity >= 60 else "media" if self.severity >= 35 else "baja"


def _clamp(x, lo=0, hi=100):
    return max(lo, min(hi, x))


BOTS_SETUP = ("sv_cheats 1; mp_roundtime_defuse 60; mp_freezetime 0; sv_infinite_ammo 1; "
              "mp_buy_anywhere 1; bot_kick; mp_warmup_end")


def diagnose(M: dict, W: dict | None = None, per_match: list[tuple[str, dict, dict]] | None = None
             ) -> tuple[list[Issue], list[str]]:
    issues: list[Issue] = []
    good: list[str] = []
    W = W or {}

    # ---------- colocación de mira: altura ----------
    if M.get("placement_n", 0) >= 6:
        v = M["placement_v_units_median"]
        low = M.get("placement_low_pct") or 0
        high = M.get("placement_high_pct") or 0
        if v > 6 or low > 35:
            sev = _clamp((v - 4) * 4 + (low - 25) * 1.2)
            issues.append(Issue(
                "placement_low", "Mira demasiado baja", sev,
                f"Cuando aparece el rival, tu mira está de media ~{v * CM:.0f} cm por debajo de su cabeza "
                f"(en el {low:.0f}% de los duelos, a la altura del pecho o más abajo).",
                "Cada vez que el rival aparece tienes que subir la mira antes de disparar. Eso te cuesta "
                "milisegundos y te lleva a dar al cuerpo en vez de a la cabeza.",
                ["Mueve la mira siempre a la altura de la cabeza, también al andar, girar esquinas o subir escaleras.",
                 "Usa el mapa como referencia: líneas de ladrillos, marcos de puertas y bordes de cajas suelen estar a la altura de la cabeza.",
                 "Al pasar por desniveles (rampas, escaleras, cajas) ajusta la altura antes de asomar, no después.",
                 "Si te notas mirando al suelo al moverte, baja algo la sensibilidad vertical de tu gesto y piensa en 'deslizar' la mira por la pared."],
                [Drill("Aim Botz: paseo a la cabeza", 8,
                       "Mapa 'Aim Botz - Training' del Workshop. Camina entre los bots sin disparar con la mira siempre a la altura de sus cabezas. "
                       "Después, mismo ejercicio disparando solo cuando la mira ya está en la cabeza."),
                 Drill("Recorrido de mapa con bots quietos", 10,
                       f"Partida privada en tu mapa habitual. Consola: {BOTS_SETUP}; bot_add_t (x5); bot_stop 1. "
                       "Recorre las rutas normales y limpia cada ángulo con la mira a la altura de la cabeza."),
                 Drill("Mapa de prefire", 10,
                       "Mapas de prefire del Workshop (por ejemplo los de Yprac) en el mapa que más juegas. Objetivo: que la mira ya esté en la cabeza cuando el bot aparezca.")],
                ["placement_low"]))
        elif v < -10 or high > 35:
            issues.append(Issue(
                "placement_high", "Mira demasiado alta", _clamp((-v - 8) * 4 + (high - 25)),
                f"Tu mira suele estar ~{-v * CM:.0f} cm por encima de la cabeza al aparecer el rival.",
                "Bajar la mira para corregir también cuesta tiempo, y en spray te hace perder la primera bala.",
                ["Fíjate en la altura real de la cabeza del rival en cada ángulo: agachado o en una caja cambia.",
                 "Usa referencias del mapa (bordes, ladrillos) para colocar la mira a la altura exacta."],
                [Drill("Aim Botz: paseo a la cabeza", 8, "Camina entre bots con la mira justo a la altura de su cabeza, sin pasarte."),
                 Drill("Mapa de prefire", 10, "Mapas de prefire del Workshop en tu mapa principal.")],
                ["placement_low"]))
        else:
            good.append(f"Altura de mira correcta: de media a {abs(v) * CM:.0f} cm de la cabeza al aparecer el rival.")

        deg = M["placement_deg_median"]
        h = M["placement_h_units_median_abs"]
        if deg > 4.5:
            issues.append(Issue(
                "placement_side", "Mira lejos de donde aparece el rival", _clamp((deg - 3.5) * 14),
                f"Cuando ves al rival, tu mira está de media a {deg:.1f}º ({h * CM:.0f} cm de lado) de su cabeza. "
                "Cuanto más lejos, más largo el flick y más fácil fallarlo.",
                "Pre-apuntar al sitio exacto por donde va a salir el rival convierte un flick difícil en un ajuste pequeño.",
                ["Antes de asomar, apunta al borde de la esquina por donde aparecerá la cabeza, no al centro del pasillo.",
                 "Corta los ángulos por partes (slicing): abre la esquina poco a poco con la mira pegada a la pared.",
                 "Mira la siguiente posición probable antes de llegar a ella, no al suelo ni a la pared que ya has limpiado."],
                [Drill("Mapa de prefire", 12, "Mapas de prefire del Workshop en tu mapa principal; repite cada ruta hasta no necesitar flick."),
                 Drill("Slicing con bots", 10,
                       f"Partida privada: {BOTS_SETUP}; bot_add_ct (x5); bot_stop 1; bot_place delante de ti en esquinas. "
                       "Abre cada esquina despacio con la mira en el borde.")],
                ["placement_side"]))
        else:
            good.append(f"Pre-aim sólido: la mira está a solo {deg:.1f}º del rival cuando aparece.")

    # ---------- counter-strafe ----------
    if M.get("strafe_n", 0) >= 6:
        mv = M["moving_first_shot_pct"]
        if mv > 20:
            hit_mv = M.get("moving_first_shot_hit_pct")
            hit_st = M.get("still_first_shot_hit_pct")
            comp = ""
            if hit_mv is not None and hit_st is not None and hit_st > hit_mv:
                comp = f" Primera bala parado: {hit_st:.0f}% de acierto; en movimiento: {hit_mv:.0f}%."
            rf = W.get("rifle", {})
            if rf.get("moving") is not None and rf["moving"] > mv + 5:
                comp += f" Con rifle sube al {rf['moving']:.0f}%."
            issues.append(Issue(
                "counter_strafe", "Disparas en movimiento (counter-strafe)", _clamp((max(mv, rf.get("moving") or 0) - 12) * 2.2),
                f"El {mv:.0f}% de tus primeros disparos salen con demasiada velocidad para ser precisos.{comp}",
                "En CS2 la imprecisión por movimiento es enorme: aunque la mira esté en la cabeza, la bala no va ahí.",
                ["Al ver al rival, pulsa la tecla contraria a la dirección en la que te mueves (A→D o D→A) para frenar en seco, y dispara justo al pararte.",
                 "Con rifles, frena del todo. Con pistolas tienes algo más de margen, pero el primer disparo siempre parado.",
                 "No dispares mientras saltas ni bajando de una caja: espera a tocar el suelo.",
                 "Si 'peekeas' con W, para con S antes de disparar o, mejor, asoma de lado con A/D."],
                [Drill("Counter-strafe con velocímetro", 8,
                       "Partida privada, consola: sv_cheats 1; cl_showpos 1. Muévete A-D y frena con la tecla contraria; "
                       "la velocidad que ves arriba a la izquierda tiene que bajar a casi 0 en un instante. Luego añade un disparo justo al parar."),
                 Drill("Aim Botz: ADAD + tap", 10,
                       "En Aim Botz, haz strafe A-D delante de un bot, frena y dispara una sola bala a la cabeza. Repite, sin disparar nunca en movimiento."),
                 Drill("Deathmatch solo frenando", 10,
                       "DM normal con una regla: cada disparo tiene que ser tras un counter-strafe. Fallar está bien; disparar en movimiento no.")],
                ["moving"]))
        else:
            good.append(f"Buen counter-strafe: solo el {mv:.0f}% de tus primeros disparos salen en movimiento.")
    air = M.get("airborne_pct") or 0
    if air > 5:
        issues.append(Issue(
            "airborne", "Disparos en el aire", _clamp(air * 4),
            f"El {air:.0f}% de tus ráfagas empiezan mientras estás saltando o cayendo.",
            "Disparar en el aire es casi aleatorio con cualquier arma salvo a quemarropa.",
            ["Si saltas para cambiar de posición, no dispares hasta aterrizar.",
             "Para jiggle peeks o ver información, salta sin intención de disparar."],
            [Drill("Deathmatch sin saltar", 10, "Una sesión de DM prohibiéndote saltar para reforzar el hábito.")], ["moving"]))

    # ---------- primera bala ----------
    fb = M.get("first_bullet_pct")
    if fb is not None and M.get("first_bullet_n", 0) >= 8:
        if fb < 35:
            issues.append(Issue(
                "first_bullet", "Primera bala imprecisa", _clamp((40 - fb) * 2.5),
                f"Solo aciertas la primera bala en el {fb:.0f}% de los duelos"
                + (f" ({M['first_bullet_rifle_pct']:.0f}% con rifles)." if M.get("first_bullet_rifle_pct") is not None else "."),
                "La primera bala es la más precisa del arma. Si la fallas, empiezas el duelo con desventaja y entras en el spray.",
                ["Coloca, frena y dispara: los tres pasos en orden. No dispares mientras la mira todavía se mueve.",
                 "Prioriza la precisión sobre la velocidad en el entreno; la velocidad llega sola.",
                 "Si tu mira tiembla al llegar al objetivo, revisa la sensibilidad: puede que sea demasiado alta."],
                [Drill("Aim Botz: one tap a la cabeza", 10,
                       "Bots quietos a media distancia. Una bala por bot, siempre parado y a la cabeza. Cuenta aciertos de 50 intentos."),
                 Drill("Aim trainer: precisión de clic", 10,
                       "Aim Lab 'Microshot' / 'Sixshot' o KovaaK's '1wall 6targets small'. Busca acertar más del 90%, no la puntuación.")],
                ["early", "duel_lost"]))
        else:
            good.append(f"Primera bala fiable: aciertas el {fb:.0f}% de las veces.")

    # ---------- flicks ----------
    ov = M.get("overshoot_pct")
    if ov is not None and M.get("flicks_n", 0) >= 5 and ov > 25:
        issues.append(Issue(
            "overshoot", "Te pasas de largo en los flicks", _clamp((ov - 15) * 2),
            f"En el {ov:.0f}% de los flicks la mira cruza al rival y tienes que volver antes de disparar.",
            "Pasarte y corregir añade un segundo movimiento. Suele venir de sensibilidad alta, de tensión en la mano o de mover el brazo a ciegas.",
            ["Haz flicks más cortos y frena con la muñeca y los dedos al llegar.",
             "Mejor que pasarte es quedarte algo corto: el ajuste final hacia delante es más natural.",
             "Prueba a bajar un 10–15% la sensibilidad durante una semana y compara.",
             "Relaja el agarre: un ratón apretado rebota al frenar."],
            [Drill("Aim trainer: flicks controlados", 10,
                   "Aim Lab 'Spidershot' (precisión) o KovaaK's 'Tile Frenzy'. Velocidad baja; céntrate en frenar justo en el objetivo."),
             Drill("Aim Botz: flicks lentos", 8,
                   "Flick de bot a bot frenando en la cabeza. Si te pasas, repite ese flick más despacio.")],
            ["overshoot"]))
    early = M.get("early_pct")
    if early is not None and M.get("first_bullet_n", 0) >= 8 and early > 30:
        issues.append(Issue(
            "early", "Disparas antes de tener la mira encima", _clamp((early - 20) * 2),
            f"En el {early:.0f}% de los duelos la primera bala sale cuando la mira todavía no está sobre el rival.",
            "Es un problema de 'trigger discipline': el clic se adelanta al movimiento. Gastas la bala buena en el aire.",
            ["Piensa 'llego, paro, disparo'. El clic va después de que la mira esté quieta en la cabeza.",
             "En el entreno, castígate las balas fuera: mejor perder 100 ms que la primera bala."],
            [Drill("Aim trainer: confirmar antes de clic", 10,
                   "Aim Lab 'Microshot' o KovaaK's 'Pasu' (versión de precisión). Acierto mínimo del 90%."),
             Drill("Aim Botz: tap tras pausa", 8, "Llega a la cabeza, cuenta mentalmente 'uno' y dispara. Ve reduciendo la pausa.")],
            ["early"]))

    # ---------- spray ----------
    s24, s510 = M.get("spray_2_4", (None, 0)), M.get("spray_5_10", (None, 0))
    if s510[1] >= 15 and s24[0] is not None and s510[0] is not None:
        drop = s510[0] / max(s24[0], 1)
        if drop < 0.6:
            issues.append(Issue(
                "spray", "Control del spray", _clamp((0.75 - drop) * 140),
                f"Aciertas el {s24[0]:.0f}% de las balas 2–4, pero solo el {s510[0]:.0f}% de las balas 5–10.",
                "A partir de la cuarta o quinta bala el retroceso domina. Sin compensarlo, el spray sube por encima de la cabeza.",
                ["Tira la mira hacia abajo desde la primera bala (con el AK el tirón fuerte va en las balas 2–8) y luego sigue el patrón de lado a lado.",
                 "Si tienes que cambiar de objetivo en spray, mantén el tirón hacia abajo mientras mueves de lado.",
                 "A media/larga distancia no hace falta vaciar el cargador: ráfagas de 3–5 balas."]
                + (["Haces casi todos los sprays con la AUG/SG 553: su patrón es otro y con mira se mueve menos. Practica el spray con ella, no solo con la AK."]
                   if M.get("spray_weapon") in ("aug", "sg556") else []),
                [Drill("Spray en pared", 8,
                       "Partida privada: sv_cheats 1; sv_infinite_ammo 1; sv_showimpacts 1. Spray de 10 balas a un punto de la pared a 10–15 m; "
                       "los impactos deben quedar en un círculo pequeño. AK y M4."),
                 Drill("Spray a bots", 10,
                       "Aim Botz: sprays de 10 balas a un bot lejano, después dos bots (spray transfer). También sirven los mapas de recoil del Workshop."),
                 Drill("DM con ráfagas", 10, "DM con rifle: ráfagas de 5 balas como máximo y reset.")],
                ["spray"]))
        else:
            good.append("Spray consistente: mantienes la precisión pasadas las primeras balas.")
    ls, lsb = M.get("long_sprays", 0), M.get("long_sprays_bad", 0)
    if lsb >= 2:
        issues.append(Issue(
            "long_spray", "Vacías el cargador a larga distancia", _clamp(lsb * 15),
            f"{lsb} de tus {ls} sprays largos a más de ~35 m acertaron menos del 20% de las balas.",
            "De lejos el spray se abre demasiado. Tap o ráfagas cortas aciertan más y te dejan balas para el siguiente.",
            ["A más de 30 m: tap (1 bala) o ráfaga de 2–3, deja que la mira se recupere y repite.",
             "Si fallas las primeras, para y reajusta en vez de seguir disparando."],
            [Drill("Aim Botz larga distancia", 8, "Bots lejanos: solo taps y ráfagas de 2–3 balas a la cabeza.")],
            ["spray"]))

    # ---------- tiempo hasta daño ----------
    ttd = M.get("ttd_ms_median")
    if ttd is not None:
        if ttd > 550:
            issues.append(Issue(
                "slow_ttd", "Tardas en hacer daño", _clamp((ttd - 450) / 6),
                f"Desde que ves al rival hasta tu primer impacto pasan ~{ttd:.0f} ms de media.",
                "Suele mejorar con la colocación de mira: si ya estás apuntando bien, solo te queda reaccionar y hacer clic.",
                ["Trabaja primero la colocación de mira: es lo que más reduce este tiempo.",
                 "Juega los ángulos sabiendo de dónde va a salir el rival, con el dedo preparado."],
                [Drill("Aim trainer de reacción", 8, "Aim Lab 'Gridshot' o 'Reflexshot' para la velocidad de respuesta."),
                 Drill("Deathmatch de calentamiento", 10, "DM antes de las partidas, priorizando la colocación de mira.")],
                ["placement_side", "placement_low"]))
        elif ttd < 420:
            good.append(f"Rápido haciendo daño: ~{ttd:.0f} ms desde que ves al rival.")

    # ---------- duelos ----------
    dn = M.get("deaths_shot_no_dmg_pct")
    if dn is not None and M.get("deaths", 0) >= 6 and dn > 30:
        issues.append(Issue(
            "duel_lost", "Pierdes duelos sin hacer daño", _clamp((dn - 20) * 2),
            f"En el {dn:.0f}% de tus muertes llegaste a disparar al rival sin hacerle daño.",
            "Suele ser la suma de los fallos de arriba: mira mal colocada, disparo en movimiento o primera bala fuera.",
            ["Revisa los clips de estos duelos: ¿estabas parado?, ¿dónde estaba la mira al aparecer?, ¿disparaste antes de llegar?"],
            [Drill("Revisión de clips", 10, "Mira los clips de este informe a 0,25x y apunta qué falló en cada uno.")],
            ["duel_lost"]))

    # ---------- AWP ----------
    sn = W.get("sniper")
    if sn and sn["n"] >= 6:
        if sn["first_hit"] is not None and sn["first_hit"] >= 55:
            good.append(f"AWP fiable: aciertas el {sn['first_hit']:.0f}% de tus disparos ({sn['kills']} kills).")
        ch, fh = sn.get("close_hit"), sn.get("far_hit")
        if sn["close_n"] >= 3 and ch is not None and ch < 50 and (fh is None or fh >= ch + 15):
            issues.append(Issue(
                "awp_close", "AWP a corta distancia", _clamp(30 + (50 - ch)),
                f"Con AWP aciertas el {fh:.0f}% de lejos, pero solo el {ch:.0f}% a menos de 18 m ({sn['close_n']} disparos).",
                "De cerca el rival ocupa más pantalla y se mueve más rápido por tu mira: el flick es más largo y el error de un "
                "par de grados ya es fallo. Además, a esa distancia sueles tener menos tiempo para estabilizar.",
                ["De cerca, juega más atrás o con más ángulo para no tener que hacer flicks grandes.",
                 "Coloca la mira donde va a salir el rival y deja que entre en ella, en vez de ir a buscarlo.",
                 "Si el rival ya está encima, cambia a pistola: suele ser más rápido que un flick largo con AWP.",
                 "No dispares en el mismo instante en que haces scope: espera a que la mira deje de moverse."],
                [Drill("Aim Botz con AWP a corta", 10,
                       "Bots a 5–15 m. Scope, flick corto a la cabeza o al pecho, disparo, unscope. Prioriza el acierto, no la velocidad."),
                 Drill("Aim Botz: cambio a pistola", 6,
                       "Con AWP en mano, pulsa Q para cambiar a pistola y remata al bot. Que el cambio salga solo.")],
                ["overshoot", "early", "placement_side"]))
        elif sn["first_hit"] is not None and sn["first_hit"] < 45:
            issues.append(Issue(
                "awp_acc", "Precisión con AWP", _clamp((50 - sn["first_hit"]) * 3),
                f"Aciertas el {sn['first_hit']:.0f}% de tus disparos con AWP.",
                "Con AWP cada disparo cuenta: un fallo te deja expuesto mientras recargas el cerrojo.",
                ["Dispara completamente parado y con el scope ya estable.",
                 "Mantén la mira en el ángulo y deja que el rival entre en ella."],
                [Drill("Aim Botz con AWP", 10, "Scope, flick corto, disparo, unscope. Busca un 80% de aciertos.")],
                ["early", "overshoot"]))

    # ---------- irregularidad entre partidas ----------
    if per_match and len(per_match) >= 2:
        fr = [(n, w.get("rifle", {}).get("first_hit"), w.get("rifle", {}).get("moving")) for n, m, w in per_match]
        fr = [x for x in fr if x[1] is not None and x[2] is not None]
        if len(fr) >= 2:
            best = max(fr, key=lambda x: x[1]); worst = min(fr, key=lambda x: x[1])
            if best[1] - worst[1] >= 15:
                link = ""
                if worst[2] > best[2] + 10:
                    link = (f" En {worst[0]} disparaste en movimiento el {worst[2]:.0f}% de las veces con rifle, frente al "
                            f"{best[2]:.0f}% en {best[0]}. Gran parte de la diferencia viene de ahí, no de tu puntería.")
                issues.append(Issue(
                    "irregular", "Rendimiento irregular entre partidas", _clamp(45 + (best[1] - worst[1])),
                    f"Primera bala con rifle: {best[1]:.0f}% en {best[0]} y {worst[1]:.0f}% en {worst[0]}.{link}",
                    "Cuando la técnica básica (frenar antes de disparar) no es automática, depende de cómo estés ese día: "
                    "con nervios, prisa o cansancio es lo primero que se pierde.",
                    ["Haz que el counter-strafe sea un hábito, no algo que tienes que pensar: es lo que da regularidad.",
                     "Calienta siempre igual antes de jugar (10–15 min) para empezar cada partida con las mismas sensaciones.",
                     "Si notas que vas acelerado, juega un poco más pausado: menos peeks corriendo, más ángulos frenados."],
                    [Drill("Counter-strafe con velocímetro", 8,
                           "Partida privada, consola: sv_cheats 1; cl_showpos 1. Muévete A-D y frena con la tecla contraria; "
                           "la velocidad tiene que bajar a casi 0 en un instante. Luego añade un disparo justo al parar."),
                     Drill("Deathmatch solo frenando", 10,
                           "DM con rifle con una regla: cada disparo tiene que ser tras un counter-strafe.")],
                    ["moving"]))

    for i in issues:
        if i.key in ("counter_strafe", "airborne"):
            i.category = "Movimiento"
    issues.sort(key=lambda i: -i.severity)
    return issues, good


MECH_POOL = [
    Drill("Aim Botz: one taps a la cabeza", 10,
          "Bots quietos a media distancia. Una bala por bot, siempre parado y a la cabeza. Cuenta aciertos de 50 intentos."),
    Drill("Aim trainer: flicks de precisión", 10,
          "Aim Lab 'Spidershot' (precisión) o KovaaK's 'Tile Frenzy'. Velocidad media; prioriza el acierto, no la puntuación."),
    Drill("Aim trainer: micro-correcciones", 8,
          "Aim Lab 'Microshot' o KovaaK's '1wall 6targets small'. Objetivos pequeños y cercanos: busca más del 90% de acierto."),
    Drill("Aim trainer: tracking", 8,
          "Aim Lab 'Strafetrack' o KovaaK's 'Close Long Strafes'. Sigue al objetivo sin despegarte: mejora el control fino del ratón."),
    Drill("Counter-strafe con velocímetro", 8,
          "Partida privada, consola: sv_cheats 1; cl_showpos 1. A-D y frena con la tecla contraria: la velocidad tiene que caer a casi 0. Luego añade un disparo al parar."),
    Drill("Aim Botz: ADAD + tap", 8,
          "Strafe A-D delante de un bot, frena y dispara una sola bala a la cabeza. Nunca dispares en movimiento."),
    Drill("Spray en pared", 8,
          "sv_cheats 1; sv_infinite_ammo 1; sv_showimpacts 1. Sprays de 10 balas con AK y M4 a un punto a 10–15 m; los impactos deben quedar juntos."),
    Drill("Spray transfer a bots", 8,
          "Aim Botz: spray de 10 balas a un bot y pasa a otro sin soltar el clic, manteniendo el tirón hacia abajo."),
    Drill("Peeks laterales con bots", 8,
          "bot_stop 1 con bots tras esquinas. Asoma con A/D, frena y dispara a la cabeza; vuelve a cubrirte. Nunca con W."),
    Drill("Prefire de mapa", 10,
          "Mapas de prefire del Workshop en tu mapa principal: la mira ya en la cabeza cuando aparece el bot."),
]
WARMUP = Drill("Calentamiento", 8, "Aim Botz a ritmo suave: one taps a la cabeza, parado, para despertar la mano.")
DM = Drill("Deathmatch con un objetivo", 12,
           "DM (mejor solo headshots si encuentras servidor) aplicando UNA cosa del día: frenar antes de disparar, mira a la cabeza o ráfagas cortas.")
MECH_WORDS = ("revis", "demo", "estudio", "retakes", "flashes con un amigo", "granadas en tu mapa", "pop-flash", "recorridos")


def _is_mech(d: Drill) -> bool:
    n = (d.name + " " + d.how).lower()
    return not any(w in n for w in MECH_WORDS)


def build_routine(issues: list[Issue]) -> list[dict]:
    """Rutina semanal mecánica (~45 min/día): sobre todo aim, más la mecánica de movimiento. Sin revisar demos."""
    NOT_MECH = {"irregular", "hold_bad", "repeek", "running", "reload"}
    aim = [i for i in issues if i.category == "Aim" and i.key not in NOT_MECH and i.severity >= 15]
    mov = [i for i in issues if i.category == "Movimiento" and i.key not in NOT_MECH and i.severity >= 15]
    if not any(i.key == "counter_strafe" for i in mov) and any(i.key == "irregular" for i in issues):
        mov.insert(0, next(i for i in issues if i.key == "irregular"))
    focus = []
    for i in aim[:3] + mov[:1]:
        drills = [d for d in i.drills if _is_mech(d)]
        if drills:
            focus.append((i.title, drills))
    if not focus:
        focus = [("Puntería general", MECH_POOL[:3])]
    names = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
    days = []
    pool_i = 0
    for d, name in enumerate(names):
        if d == 6:
            days.append(dict(day=name, focus="Test semanal", blocks=[
                WARMUP,
                Drill("Benchmark de aim", 10, "Repite los mismos 3 escenarios del aim trainer cada domingo y apunta la puntuación para ver tu progreso."),
                Drill("Deathmatch libre", 15, "DM sin objetivo concreto: comprueba si lo trabajado ya sale solo.")]))
            continue
        title, drills = focus[d % len(focus)]
        blocks = [WARMUP] + drills[:2]
        # un ejercicio mecánico extra que va rotando cada día para no hacer siempre lo mismo
        for _ in range(len(MECH_POOL)):
            extra = MECH_POOL[pool_i % len(MECH_POOL)]; pool_i += 1
            if all(extra.name != b.name for b in blocks):
                blocks.append(extra)
                break
        if sum(b.minutes for b in blocks) < 30:
            nxt = focus[(d + 1) % len(focus)][1]
            for dr in nxt:
                if all(dr.name != b.name for b in blocks):
                    blocks.append(dr); break
        blocks.append(DM)
        days.append(dict(day=name, focus=title, blocks=blocks))
    return days
