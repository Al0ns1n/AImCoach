"""Diagnóstico de movimiento y decisiones a partir de las métricas de tactics.py."""
from __future__ import annotations

from .coaching import Drill, Issue, _clamp, BOTS_SETUP
from .tactics import place_es

MOV, DEC = "Movimiento", "Decisiones"


def diagnose_tactics(T: dict, aimM: dict | None = None, per_match: list[tuple[str, dict]] | None = None):
    issues: list[Issue] = []
    good: list[str] = []
    aimM = aimM or {}
    deaths = T.get("deaths", 0) or 0

    # ================= MOVIMIENTO =================
    hw, pw, hn = T.get("hold_win"), T.get("peek_win"), T.get("hold_n", 0)
    if hn >= 8 and hw is not None and pw is not None:
        if hw < 42 and pw - hw >= 10:
            issues.append(Issue(
                "hold_bad", "Pierdes los duelos cuando aguantas ángulos", _clamp(40 + (pw - hw)),
                f"Aguantando un ángulo ganas el {hw:.0f}% de los duelos ({hn}); cuando haces peek, el {pw:.0f}%.",
                "En CS2 el que asoma tiene ventaja (peeker's advantage): te ve una fracción de segundo antes de que tú le veas. "
                "Si aguantas siempre en el sitio típico y a la vista, el rival sabe dónde mirar y llega con la mira preparada.",
                ["Aguanta desde posiciones poco habituales (off-angles) o pegado a la cobertura, para que el rival tenga que exponerse más que tú.",
                 "Después de un contacto o de dar información, cambia de sitio: no aguantes dos veces el mismo ángulo.",
                 "Si sabes que van a venir, usa granadas para aguantar (un molotov retrasa, una flash al asomar te da el duelo).",
                 "Ten la mira justo en el borde por el que saldrá la cabeza, no en medio del pasillo."],
                [Drill("Off-angles con bots", 12,
                       f"Partida privada: {BOTS_SETUP}; bot_add_t (x3). Prueba en cada sitio 3 posiciones distintas para aguantar y "
                       "comprueba desde dónde te ven antes (ponte en el lado del bot con bot_place)."),
                 Drill("Revisa la demo desde el rival", 10,
                       "En los duelos que pierdes aguantando, mira la demo desde los ojos del rival: ¿te ve antes que tú a él? ¿estabas en el sitio típico?")],
                ["flank"], MOV))
        elif hw >= 50:
            good.append(f"Aguantas bien los ángulos: ganas el {hw:.0f}% de esos duelos.")

    wn, wpct = T.get("peek_W_n", 0), T.get("w_peek_pct")
    if wpct is not None and T.get("peek_n", 0) >= 8:
        if wpct > 15 and wn >= 3:
            issues.append(Issue(
                "wpeek", "Asomas caminando hacia delante (peek con W)", _clamp(25 + wpct * 1.5),
                f"El {wpct:.0f}% de tus peeks son con W ({wn} duelos).",
                "Con W te expones de frente durante más tiempo y no puedes frenar con un counter-strafe: disparas en movimiento o tarde.",
                ["Asoma siempre de lado (A o D) y frena con la tecla contraria en cuanto veas al rival.",
                 "Acércate a la esquina con W, pero el último paso antes de asomar hazlo de lado."],
                [Drill("Peeks laterales con bots", 10,
                       f"Partida privada: {BOTS_SETUP}; bot_add_t (x2); bot_stop 1. Esquina a esquina: asoma con A/D, frena, dispara. Nunca con W.")],
                ["wpeek"], MOV))
        else:
            good.append(f"Buenos peeks: el {100 - wpct:.0f}% de las veces asomas de lado (A/D), no de frente.")
    if T.get("peek_salto_n", 0) >= 3 and (T.get("peek_salto_win") or 0) < 40:
        issues.append(Issue(
            "jumppeek", "Duelos saltando", _clamp(20 + T["peek_salto_n"] * 4),
            f"Entraste en {T['peek_salto_n']} duelos saltando y ganaste el {T['peek_salto_win']:.0f}%.",
            "El jump-peek sirve para ver información sin pelear. Si te encuentran mientras saltas, disparas casi a ciegas.",
            ["Usa el salto solo para mirar (y no dispares). Si quieres pelear, asoma de lado y frena."],
            [Drill("Jump-peek de información", 6, "En partida privada, practica saltar para ver un ángulo y volver a cubrirte sin disparar.")],
            ["wpeek"], MOV))
    rp = T.get("death_repeek", 0)
    if rp >= 2:
        issues.append(Issue(
            "repeek", "Vuelves a asomar por el mismo sitio tras una kill", _clamp(25 + rp * 8),
            f"{rp} veces moriste poco después de una kill, casi en el mismo sitio.",
            "Después de una kill, el resto del equipo rival sabe exactamente dónde estás y te está esperando.",
            ["Tras una kill, recoloca: cambia de ángulo, retrocede o espera a que te tradeen.",
             "Si tienes que volver a asomar, hazlo con una flash o desde otra posición."],
            [Drill("Revisa los re-peeks", 8, "Mira los momentos 'Re-peek tras kill' del informe y piensa adónde podías haberte movido.")],
            ["repeek"], MOV))
    run = T.get("death_running", 0)
    if run >= 2:
        issues.append(Issue(
            "running", "Te pillan corriendo", _clamp(30 + run * 10),
            f"{run} muertes yendo a toda velocidad, sin llegar a disparar.",
            "Correr hace ruido y te deja sin poder disparar con precisión: si te encuentras a alguien, pierdes el duelo.",
            ["Cerca de zonas donde puede haber rivales, camina (Shift) y despeja los ángulos uno a uno.",
             "Corre solo por zonas que tu equipo ya controla."],
            [Drill("Recorridos con Shift", 8, "Recorre tus rutas habituales marcando dónde dejas de correr y empiezas a caminar.")],
            ["caught_running"], MOV))
    if T.get("crouch_n", 0) >= 5 and (T.get("crouch_win") or 0) < 35:
        issues.append(Issue(
            "crouch", "Te agachas en los duelos y los pierdes", _clamp(20 + T["crouch_n"] * 3),
            f"Te agachaste en {T['crouch_n']} duelos y ganaste el {T['crouch_win']:.0f}%.",
            "Agacharse te deja quieto y predecible; muchas veces metes la cabeza justo donde apunta el rival.",
            ["Agáchate solo en sprays a media distancia o cuando el rival ya está en tu mira. Si no, counter-strafe y tap."],
            [Drill("DM sin agacharse", 10, "Una sesión de deathmatch sin pulsar Ctrl para quitarte el hábito.")],
            [], MOV))
    rl = T.get("death_reloading", 0)
    if rl >= 2:
        issues.append(Issue(
            "reload", "Recargas en mal momento", _clamp(25 + rl * 10),
            f"{rl} muertes justo después de empezar a recargar.",
            "Recargar con el rival cerca te deja indefenso varios segundos.",
            ["Recarga solo detrás de cobertura y lejos de la línea de visión.",
             "Si te quedan pocas balas tras un duelo, cambia a pistola antes que recargar asomado."],
            [Drill("Hábito de recarga", 5, "En DM, recarga solo cuando estés cubierto aunque te queden pocas balas.")],
            ["reload"], MOV))

    # ================= DECISIONES =================
    alone = T.get("death_alone_untraded", 0)
    # las muertes en las que ya no quedaba ningún compañero vivo no cuentan: nadie podía tradearte
    can_trade = deaths - T.get("death_last_alive", 0)
    if can_trade >= 6 and alone / can_trade > 0.28:
        pct = 100 * alone / can_trade
        last = T.get("death_last_alive", 0)
        issues.append(Issue(
            "alone", "Mueres solo, sin opción de trade", _clamp(30 + pct),
            f"En {alone} de tus {can_trade} muertes con compañeros vivos ({pct:.0f}%) no había ninguno a menos de ~25 m para devolver la kill."
            + ((" No cuenta 1 muerte en la que eras el último vivo." if last == 1 else f" No cuentan {last} muertes en las que eras el último vivo.") if last else ""),
            "Si mueres lejos de tu equipo, tu muerte sale gratis: el rival no paga nada y tu equipo queda en inferioridad.",
            ["Juega a distancia de trade de un compañero: uno asoma y el otro, 1–2 segundos detrás, puede devolver la kill.",
             "Si vas solo a un sitio, juega para dar información y sobrevivir, no para ganar duelos.",
             "Antes de pelear, mira el radar: ¿hay alguien cerca que pueda ayudarte?"],
            [Drill("Revisión con el radar", 10,
                   "Mira en la demo tus muertes 'sin apoyo' con el radar visible: ¿dónde estaba tu equipo? ¿podías esperar o ir con alguien?")],
            ["alone"], DEC))
    tp, to = T.get("trade_pct"), T.get("trade_opps", 0)
    if tp is not None and to >= 8:
        if tp < 25:
            issues.append(Issue(
                "trade", "No devuelves las kills de tus compañeros", _clamp(30 + (25 - tp) * 2),
                f"Cuando un compañero muere cerca de ti y podías ir a por el rival, solo devuelves la kill el {tp:.0f}% de las veces ({T['trades_done']} de {to}).",
                "Justo después de una kill, el rival está quieto, recargando o expuesto. Es el mejor momento para ganarle.",
                ["Cuando caiga un compañero cerca, asoma enseguida al sitio desde el que le han disparado.",
                 "Colócate para poder ver el mismo ángulo que tu compañero, un poco por detrás, no en otra zona.",
                 "Pide a tu equipo que diga dónde estaba el rival que le mató."],
                [Drill("Retakes / trades en pareja", 15,
                       "Juega retakes o 2v2 con un amigo: uno entra y el otro devuelve la kill. Practicad la distancia y el timing.")],
                ["alone"], DEC))
        elif tp >= 40:
            good.append(f"Buen trade: devuelves el {tp:.0f}% de las kills a tus compañeros cercanos.")
    nd = T.get("death_nades", 0)
    if deaths >= 6 and nd / deaths > 0.2:
        issues.append(Issue(
            "nades", "Mueres con granadas sin usar", _clamp(25 + 100 * nd / deaths),
            f"En {nd} muertes llevabas 2 o más granadas encima ({T.get('nades_left_total', 0)} granadas desperdiciadas). "
            f"Lanzas {T.get('nades_per_round') or 0:.1f} por ronda.",
            "Una granada que muere contigo es dinero tirado. Una flash antes de un duelo o un molotov para limpiar una esquina pueden decidir el duelo.",
            ["Antes de asomar a un duelo que puedes preparar, lanza algo: flash para ti, molotov a la esquina o HE si están juntos.",
             "Aprende 2–3 granadas por sitio en tus mapas principales (una smoke, una flash, un molotov).",
             "Si vas a morir o estás guardando, tira las granadas que te queden donde molesten al rival."],
            [Drill("Granadas en tu mapa", 12,
                   "Partida privada: sv_cheats 1; sv_infinite_ammo 1; sv_grenade_trajectory_prac_pipreview 1. Aprende 2 granadas nuevas por sesión; "
                   "con sv_rethrow_last_grenade repites la última."),
             Drill("Pop-flash para ti", 8,
                   "Practica lanzar una flash que explote justo al asomar (rebote en pared o techo) y peek inmediato.")],
            ["nades"], DEC))
    tf, ef = T.get("team_flashed", 0), T.get("enemies_flashed", 0)
    if tf >= 3 and tf >= ef * 0.5:
        issues.append(Issue(
            "teamflash", "Ciegas a tus compañeros", _clamp(20 + tf * 5),
            f"Has cegado a {tf} compañeros y a {ef} enemigos.",
            "Una flash que ciega a tu equipo en el momento del duelo regala la ronda.",
            ["Avisa antes de lanzar ('flash en A').",
             "Lanza las flashes por encima o por detrás de tus compañeros, no delante de su cara.",
             "Aprende pop-flashes que exploten fuera de la vista de tu equipo."],
            [Drill("Flashes con un amigo", 10,
                   "Partida privada con un amigo: él asoma y tú lanzas. Ajustad hasta que la flash ciegue solo el ángulo enemigo.")],
            [], DEC))
    elif ef >= 6:
        good.append(f"Flashes útiles: has cegado a {ef} enemigos.")
    ed = T.get("early_deaths", 0)
    if deaths >= 8 and ed / deaths > 0.25:
        issues.append(Issue(
            "early", "Mueres muy pronto en la ronda", _clamp(25 + 100 * ed / deaths),
            f"{ed} de tus {deaths} muertes fueron en los primeros 25 s de la ronda.",
            "Morir pronto deja a tu equipo 4 contra 5 durante casi toda la ronda y sin información.",
            ["Al principio de la ronda, busca información con seguridad (sonido, utilidad, jump-peeks), no duelos.",
             "Si eres el primero en contactar, dispara y retrocede: no hace falta ganar el duelo, sino no perderlo gratis."],
            [Drill("Revisa tus primeras muertes", 10, "Repasa en la demo los primeros 25 s de esas rondas: ¿qué buscabas? ¿hacía falta ese duelo?")],
            [], DEC))
    on, ow = T.get("open_n", 0), T.get("open_win")
    if on >= 6 and ow is not None:
        if ow < 45:
            issues.append(Issue(
                "opening", "Pierdes los duelos de apertura", _clamp(25 + (50 - ow) * 1.5 + on),
                f"Participaste en {on} primeras muertes de la ronda y ganaste el {ow:.0f}% "
                f"(T: {T.get('open_T_win') or 0:.0f}% de {T.get('open_T_n', 0)}, CT: {T.get('open_CT_win') or 0:.0f}% de {T.get('open_CT_n', 0)}).",
                "Perder el primer duelo deja a tu equipo 4 contra 5, y ganar esa ronda se vuelve mucho más difícil.",
                ["Si no eres el entry de tu equipo, no busques el primer duelo: deja que otro abra y tradéalo.",
                 "Si te toca abrir, hazlo con flash propia o de un compañero, nunca a pelo contra un ángulo aguantado."],
                [Drill("Entradas con flash", 10, "Practica pop-flash + peek en las 2–3 entradas que más usas en cada mapa.")],
                ["alone"], DEC))
        elif ow >= 55:
            good.append(f"Ganas el {ow:.0f}% de tus duelos de apertura.")
    if deaths >= 6 and T.get("death_flank", 0) >= 3 and T.get("death_flank", 0) / deaths > 0.12:
        issues.append(Issue(
            "flank", "Te matan desde ángulos que no estás mirando", _clamp(25 + T["death_flank"] * 6),
            f"En {T['death_flank']} muertes el rival estaba a tu lado o a tu espalda.",
            "Estar expuesto a varios ángulos a la vez te obliga a elegir uno, y te matan desde el otro.",
            ["Colócate de forma que solo puedan llegarte por un ángulo a la vez.",
             "Cuando cubras una zona, controla también la rotación o el flanco (o pide a un compañero que lo haga)."],
            [Drill("Revisión de posiciones", 10, "En la demo, en cada muerte de ese tipo, cuenta cuántos ángulos tenías abiertos a la vez.")],
            ["flank"], DEC))
    cn, cw = T.get("clutch_n", 0), T.get("clutch_win", 0)
    if cn >= 4 and cw == 0:
        issues.append(Issue(
            "clutch", "Clutches", _clamp(15 + cn * 3),
            f"Te quedaste el último vivo {cn} veces y no ganaste ninguna.",
            "En un clutch cuentan más las decisiones que el aim: aislar duelos de uno en uno y usar el tiempo y el sonido.",
            ["Busca duelos de uno en uno: muévete para no ver a dos rivales a la vez.",
             "Usa el tiempo: con la bomba plantada, el que tiene prisa es el rival.",
             "Camina con Shift y escucha: la información vale más que un peek rápido."],
            [Drill("Revisa tus clutches", 10, "Mira en la demo cada clutch: ¿peleaste contra dos a la vez? ¿usaste el tiempo?")],
            [], DEC))

    # zonas problemáticas por mapa
    for name, tm in (per_match or []):
        bad = [z for z in tm.get("zones", []) if z["deaths"] >= 4 and z["kills"] <= z["deaths"] * 0.6]
        if bad:
            z = max(bad, key=lambda z: z["deaths"] - z["kills"])
            issues.append(Issue(
                f"zone_{name}", f"Zona problemática en {name}: {place_es(z['place'])}", _clamp(25 + (z["deaths"] - z["kills"]) * 6),
                f"En {place_es(z['place'])} has muerto {z['deaths']} veces y solo has matado {z['kills']}.",
                "Si mueres muchas veces en la misma zona, el problema suele ser la posición o el plan, no el aim.",
                ["Revisa esas muertes en la demo: ¿desde dónde te matan? ¿te esperaban?",
                 f"Prueba otra posición o entra en {place_es(z['place'])} con una granada o acompañado."],
                [Drill("Estudio de zona", 10, f"Recorre {place_es(z['place'])} en partida privada y busca posiciones alternativas y granadas útiles.")],
                [], DEC))

    issues.sort(key=lambda i: -i.severity)
    return issues, good


def category_scores(aim_scores: list[tuple[str, float | None]], T: dict, aimM: dict) -> dict:
    vals = [v for _, v in aim_scores if v is not None]
    aim = sum(vals) / len(vals) if vals else None
    mv = aimM.get("moving_first_shot_pct") or 0
    deaths = T.get("deaths") or 0
    mov = 100.0
    mov -= max(0, mv - 15) * 0.9
    mov -= (T.get("w_peek_pct") or 0) * 0.8
    mov -= max(0, 45 - (T.get("hold_win") if T.get("hold_win") is not None else 45)) * 0.8
    mov -= max(0, 50 - (T.get("peek_win") if T.get("peek_win") is not None else 50)) * 0.6
    if deaths:
        mov -= 100 * (T.get("death_repeek", 0) + T.get("death_running", 0) + T.get("death_reloading", 0)) / deaths * 0.8
    dec = 100.0
    if deaths:
        dec -= 100 * T.get("death_alone_untraded", 0) / max(deaths - T.get("death_last_alive", 0), 1) * 0.45
        dec -= 100 * T.get("death_nades", 0) / deaths * 0.4
        dec -= 100 * T.get("early_deaths", 0) / deaths * 0.25
    if T.get("trade_pct") is not None and T.get("trade_opps", 0) >= 5:
        dec -= max(0, 30 - T["trade_pct"]) * 0.5
    if T.get("open_win") is not None and T.get("open_n", 0) >= 4:
        dec -= max(0, 50 - T["open_win"]) * 0.3
    dec -= T.get("team_flashed", 0) * 1.5
    return dict(aim=aim, mov=_clamp(mov), dec=_clamp(dec))
