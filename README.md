<p align="center"><img src="docs/logo.png" width="96" alt="Logo de AImCoach"></p>

<h1 align="center">AImCoach</h1>

<p align="center">Analiza tus demos de CS2 y te dice qué fallas en <b>aim</b>, <b>movimiento</b> y <b>decisiones</b>, con jugadas animadas y un plan de entreno mecánico.</p>

![Resumen del informe](docs/capturas/1-resumen.png)

## Qué hace

- **Aim:** colocación de mira al aparecer el rival, primera bala, spray bala a bala, flicks, tiempo hasta hacer daño y rendimiento por arma.
- **Sensibilidad:** te dice si bajarla, subirla o dejarla según cómo mueves la mira (si te pasas en los flicks, si te quedas corto o si tiembla), y con tu sensibilidad y DPI te da el valor exacto y los cm por vuelta.
- **Movimiento:** counter-strafe, velocidad al disparar, cómo asomas (de lado, con W o saltando), re-peeks y muertes corriendo o recargando.
- **Decisiones:** duelos de apertura, trades, muertes sin apoyo, granadas sin usar, flashes a compañeros, clutches y zonas del mapa donde pierdes más.
- **Jugadas animadas:** cada fallo se puede ver en 2D desde arriba, con el minimapa calculado a partir de la partida, los 10 jugadores, disparos, granadas, tus teclas y tu velocidad.
- **Progreso:** tu evolución día a día con todas las partidas que analizas (qué mejora, qué empeora, fallos que se repiten) y el plan de ejercicios calculado con tus partidas recientes.
- **VOD ronda a ronda:** todas las rondas analizadas enteras, de la primera a la última, con tus fallos, kills y muerte marcados en la línea de tiempo; el vídeo se para en cada fallo.
- **Plan de entreno:** una semana de rutina mecánica (unos 45 min al día) según tus fallos, con cada ejercicio explicado en una animación (bien y mal hecho).
- **Modo Entreno:** analiza las demos que grabas entrenando (aim_botz, mapas del Workshop, partidas con bots o deathmatch), guarda cada sesión y te enseña si mejoras día a día y qué corregir de tu técnica.

Funciona con demos de Premier, matchmaking y FACEIT (`.dem`, `.dem.zst`, `.dem.gz`). Es un programa portable para Windows que se abre en su propia ventana y funciona sin internet.

![Pestaña de aim](docs/capturas/2-aim.png)

![Recomendación de sensibilidad](docs/capturas/7-sensibilidad.png)

![Jugada animada](docs/capturas/4-jugada.png)

![Pestaña de decisiones](docs/capturas/3-decisiones.png)

![Modo Entreno en la app](docs/capturas/5-modo-entreno.png)

![Semana de entreno](docs/capturas/6-semana-entreno.png)

![Ejercicios explicados con animaciones](docs/capturas/8-ejercicios-explicados.png)

![VOD: cada ronda entera con los fallos marcados](docs/capturas/9-vod.png)

## Descargar

En **Releases**, descarga `AImCoach-X.Y.Z-Portable.zip`, descomprímelo donde quieras y abre `AImCoach.exe`. No hace falta instalar nada.

- Tus informes se guardan en la carpeta `Datos`, junto al `.exe`.
- Si la ventana sale en blanco, instala *Microsoft Edge WebView2 Runtime* (Windows 10 y 11 casi siempre lo traen).
- Windows SmartScreen puede avisar porque el programa no está firmado: *Más información* → *Ejecutar de todas formas*.

## Cómo se usa

1. Arrastra una o varias demos a la ventana, o márcalas en la lista de demos recientes.
2. Elige tu nombre en la partida.
3. Espera unos 30–60 s por demo: el informe se abre dentro de la app.

## Analizar tu entreno

1. Antes de entrenar, abre la consola de CS2 y escribe `record entreno` (en deathmatch, cuando ya estés dentro del servidor).
2. Al terminar, escribe `stop`. La demo se guarda en `game\csgo` y aparece en AImCoach como «Grabada con record».
3. En la app, elige **Entreno**, marca la demo y analízala.

El informe de entreno tiene tres pestañas:

- **Sesión:** tus números comparados con la sesión anterior y con el objetivo, y qué trabajar en la siguiente.
- **Progreso:** la evolución de cada métrica sesión a sesión (primera bala, kills a la cabeza, disparo sin frenar, mira en la cabeza, flicks, spray, tiempo hasta dañar, kills por minuto y precisión).
- **Técnica:** los fallos de la sesión, cómo corregirlos y un ejercicio concreto para la próxima.

Usa un nombre distinto cada día (`record entreno_martes`) para no sobrescribir la demo anterior.

## Estructura del repo

| Carpeta | Qué hay |
|---|---|
| `codigo/` | El programa en Python: `app.py` (ventana), `analizar.py` (consola) y `aimcoach/` (análisis, informe y repeticiones) |
| `codigo/extras/` | Abrir sin crear el `.exe` y la versión de consola |
| `docs/` | Logo y capturas |
| `.github/workflows/` | Compila el `.exe` en Windows y publica la Release |

## Compilar

GitHub Actions lo compila solo: cada vez que cambia `VERSION` en `codigo/app.py`, crea la Release `vX.Y.Z` con el portable y las notas de `NOVEDADES.md`.

Para hacerlo en tu PC, con Python 3.12: doble clic en `CREAR PROGRAMA.bat`. Deja la carpeta `AImCoach` con el `.exe` dentro.

Las novedades de cada versión van en `NOVEDADES.md`: salen en la Release y en el anuncio.

## Límites

- Con una sola partida la muestra es pequeña: analiza 3–5 y fíjate en lo que se repite.
- Movimiento y decisiones se miden con reglas sencillas: señalan patrones para revisar, no sustituyen a ver la jugada.
- La sensibilidad y el DPI no van en la demo.
