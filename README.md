<p align="center"><img src="docs/logo.png" width="96" alt="Logo de CS2 Aim Coach"></p>

<h1 align="center">CS2 Aim Coach</h1>

<p align="center">Analiza tus demos de CS2 y te dice qué fallas en <b>aim</b>, <b>movimiento</b> y <b>decisiones</b>, con jugadas animadas y un plan de entreno mecánico.</p>

![Resumen del informe](docs/capturas/1-resumen.png)

## Qué hace

- **Aim:** colocación de mira al aparecer el rival, primera bala, spray bala a bala, flicks, tiempo hasta hacer daño y rendimiento por arma.
- **Movimiento:** counter-strafe, velocidad al disparar, cómo asomas (de lado, con W o saltando), re-peeks y muertes corriendo o recargando.
- **Decisiones:** duelos de apertura, trades, muertes sin apoyo, granadas sin usar, flashes a compañeros, clutches y zonas del mapa donde pierdes más.
- **Jugadas animadas:** cada fallo se puede ver en 2D desde arriba, con el minimapa calculado a partir de la partida, los 10 jugadores, disparos, granadas, tus teclas y tu velocidad.
- **Entreno:** una semana de rutina mecánica (unos 45 min al día) según tus fallos.

Funciona con demos de Premier, matchmaking y FACEIT (`.dem`, `.dem.zst`, `.dem.gz`). Es un programa portable para Windows que se abre en su propia ventana y funciona sin internet.

![Pestaña de aim](docs/capturas/2-aim.png)

![Jugada animada](docs/capturas/4-jugada.png)

![Pestaña de decisiones](docs/capturas/3-decisiones.png)

## Descargar

En **Releases**, descarga `CS2-AimCoach-X.Y.Z-Portable.zip`, descomprímelo donde quieras y abre `CS2 Aim Coach.exe`. No hace falta instalar nada.

- Tus informes se guardan en la carpeta `Datos`, junto al `.exe`.
- Si la ventana sale en blanco, instala *Microsoft Edge WebView2 Runtime* (Windows 10 y 11 casi siempre lo traen).
- Windows SmartScreen puede avisar porque el programa no está firmado: *Más información* → *Ejecutar de todas formas*.

## Cómo se usa

1. Arrastra una o varias demos a la ventana, o márcalas en la lista de demos recientes.
2. Elige tu nombre en la partida.
3. Espera unos 30–60 s por demo: el informe se abre dentro de la app.

## Estructura del repo

| Carpeta | Qué hay |
|---|---|
| `codigo/` | El programa en Python: `app.py` (ventana), `analizar.py` (consola) y `aimcoach/` (análisis, informe y repeticiones) |
| `codigo/extras/` | Abrir sin crear el `.exe` y la versión de consola |
| `docs/` | Logo y capturas |
| `.github/workflows/` | Compila el `.exe` en Windows y publica la Release |

## Compilar

GitHub Actions lo compila solo: cada vez que cambia `VERSION` en `codigo/app.py`, crea la Release `vX.Y.Z` con el portable.

Para hacerlo en tu PC, con Python 3.12: doble clic en `CREAR PROGRAMA.bat`. Deja la carpeta `CS2 Aim Coach` con el `.exe` dentro.

## Límites

- Con una sola partida la muestra es pequeña: analiza 3–5 y fíjate en lo que se repite.
- Movimiento y decisiones se miden con reglas sencillas: señalan patrones para revisar, no sustituyen a ver la jugada.
- La sensibilidad y el DPI no van en la demo.
