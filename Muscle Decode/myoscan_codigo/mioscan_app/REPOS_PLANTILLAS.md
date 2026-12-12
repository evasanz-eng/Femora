# Plantillas de aplicación de escritorio para mioscan

Búsqueda hecha el 2026-12-12 con `obscura` (páginas de búsqueda y de repositorio de github.com). La API pública de GitHub devolvió "rate limit" tras las primeras consultas, así que los datos de estrellas y licencias vienen de las páginas de repositorio abiertas con obscura, salvo donde se indica. No se ha clonado, descargado ni ejecutado nada.

Notas de lectura:
- "Último push" es la fecha del último commit visto en la página del repositorio. No se ha visto el campo `pushed_at` directamente.
- "Frontend" y "licencia" están tal como aparecen en la página. Si no aparecen, se pone "no visto".
- Las capturas se han localizado por su enlace en el README; no se han abierto como imagen, así que el encaje de estilo blanco-azulado es una valoración por enlace, no visual.

## Tabla

| nombre | enlace | framework | frontend | licencia | estrellas | último push | justificación | visto |
|---|---|---|---|---|---|---|---|---|
| yphyphyph/opencode-go-gauge | https://github.com/yphyphyph/opencode-go-gauge | Python + pywebview (WebView2), SQLite, pystray | HTML/JS con Chart.js (framework de frontend no verificado) | MIT | 45 | 2026-09-28 | Mismo lenguaje que la pipeline, sin Electron, y ya es un panel de estadísticas con gráficos y capturas (stats, records, settings). | sí |
| dieharders/example-tauri-v2-python-server-sidecar | https://github.com/dieharders/example-tauri-v2-python-server-sidecar | Tauri 2 + servidor Python (FastAPI) como sidecar | no verificado (la página menciona Tailwind) | Apache-2.0 | 126 | 2025-02-16 | Muestra cómo lanzar código Python desde una app Tauri, que es justo lo que hace falta para llamar a `m9_cli.py`. Último commit antiguo. | sí |
| kitlib/tauri-app-template | https://github.com/kitlib/tauri-app-template | Tauri v2 (Rust) | React 19 + TypeScript + shadcn/ui | MIT | 103 | 2026-03-20 | Base visual limpia con componentes de panel y capturas en `screenshots/`; el tema habría que cambiarlo a blanco-azulado. Integrar Python requeriría un sidecar. | sí |
| jens-duttke/agent-monitor-for-claude | https://github.com/jens-duttke/agent-monitor-for-claude | Python + pywebview | no verificado | MIT | 25 | 2026-11-29 | Panel denso con lista + detalle, gráficos y varias capturas (overview, load, graph, compact), útil para mostrar ranking y detalle. Está pensado para Windows. | sí |
| s71m/nicegui_dashboard | https://github.com/s71m/nicegui_dashboard | NiceGUI (Python) | NiceGUI; "Vue" aparece en la página, no verificado en detalle | MIT | 56 | 2025-06-15 | Dashboard en Python puro, lo más directo para integrar la pipeline sin cambiar de lenguaje. Última actividad antigua; no se han visto capturas. | sí |
| alysonhower/tauri2-svelte5-shadcn | https://github.com/alysonhower/tauri2-svelte5-shadcn | Tauri 2 (Rust) | Svelte 5 + shadcn-svelte + TypeScript | MIT | 385 | 2026-07-28 | Plantilla Tauri con CI/CD para Windows y componentes de shadcn; buena si el equipo prefiere Svelte. No se han visto capturas. | sí |
| Stijn-B/tauri-sveltekit | https://github.com/Stijn-B/tauri-sveltekit | Tauri 2 (Rust) | SvelteKit | MIT | 159 | 2026-11-26 | Starter mínimo y ligero con captura de la app en el README; poco diseño propio, hay que construir la interfaz. | sí |
| kvnxiao/tauri-nextjs-template | https://github.com/kvnxiao/tauri-nextjs-template | Tauri 2 (Rust) | Next.js (SSG) + React + Tailwind | MIT | 691 | 2026-11-28 | Muy popular y bien mantenida, con captura. Su propio README dice que Next.js es excesivo para el frontend de Tauri y recomienda otra plantilla (no visitada). | sí |
| Mahcks/wails-vite-react-tailwind-shadcnui-ts | https://github.com/Mahcks/wails-vite-react-tailwind-shadcnui-ts | Wails (backend Go) | React 18 + Vite 5 + Tailwind v4 + shadcn/ui (según la descripción del listado) | no visto | 99 | 2026-11-17 | Estética limpia, pero el backend es Go: integrar la pipeline Python obligaría a lanzar `m9_cli.py` como proceso externo. Licencia no visible en la página. | sí |
| codingfisch/niftiview-app | https://github.com/codingfisch/niftiview-app | Python (app de escritorio y navegador) | Qt mencionado en la página; GUI exacta no confirmada. Tiene visor web (`web/viewer.mjs`) | MIT | 7 | 2026-12-06 | Visor médico 3D (NIfTI y DICOM) en Python, con CLI y versión web: referencia directa para el overlay de segmentación. Pocas estrellas; no es plantilla. | sí |
| gyorgysh/openradview | https://github.com/gyorgysh/openradview | Rust + egui + wgpu (no web) | n/a (egui) | GPL-3.0-or-later | 27 | 2026-11-09 | Visor DICOM/NIfTI de escritorio con MPR enlazado y captura en `docs/screenshots/viewer.png`; buena referencia de UI médica, no de plantilla. GPL es copyleft y no se integra con Python. | sí |

## Top 3 recomendado (en orden de prioridad)

1. **yphyphyph/opencode-go-gauge.** Cumple la prioridad 1: no es Electron, es ligero (pywebview) y está escrito en Python como la pipeline. Licencia MIT, actividad reciente y capturas de un panel con gráficos y ajustes. Falta confirmar el tono visual, que no he visto en imagen.
2. **dieharders/example-tauri-v2-python-server-sidecar.** Es el patrón de integración más útil si se quiere una app Tauri (prioridad 2) que llame a `pipeline_completa/m9_cli.py` como sidecar Python. Apache-2.0 y 126 estrellas, pero el último commit es de febrero de 2025 y el frontend no está verificado.
3. **kitlib/tauri-app-template.** Base visual más cercana al objetivo: React 19 + shadcn/ui con capturas, MIT y commit de marzo de 2026. Habría que cambiar el tema a blanco-azulado y añadir el sidecar Python por separado.

Alternativa si se prioriza el diseño de panel con lista y detalle: `jens-duttke/agent-monitor-for-claude` (Python + pywebview, MIT, varias capturas).

## Limitaciones de la búsqueda

- La API pública de GitHub devolvió "rate limit" tras las primeras consultas. Se continuó con obscura sobre las páginas de búsqueda y de repositorio.
- Las búsquedas de NiceGUI con "dashboard template", Wails y Tauri+Svelte devolvieron listados vacíos o no relevantes con obscura. No hay candidatos de Flet ni de pywebview "template" que sean plantillas reales; los que aparecen son aplicaciones concretas.
- No se encontró ningún repositorio Electron que mereciera entrar en la lista, así que no hace falta marcar ninguno.

Ficheros de trabajo (texto volcado de obscura, solo lectura de la búsqueda): `/tmp/claude-1000/-home-pepe-Escritorio-01-Universidad-Hackthon/9419c060-0eb6-496c-9f27-cd0c42fa24bc/scratchpad/`
