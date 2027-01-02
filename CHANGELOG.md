# Historial de BloodCode

## Sin publicar

- [Windows y Linux](docs/desktop.md#orientarse-en-la-ventana) muestran la ruta y el estado del documento, la selección que se adjuntará y una búsqueda en ambos sentidos. El explorador y el margen reutilizan las filas visibles al mover el puntero o el cursor.
- [macOS](docs/macos.md#orientarse-en-la-ventana) destaca el foco del teclado, la línea activa y el cliente seleccionado. El navegador reutiliza los controles al recorrer una página y el margen se ajusta al zoom.
- [Recorrido visual de las tres ediciones](README.md#prueba-con-una-función) con el proyecto Centinela, pruebas y dos alertas ficticias.

## [0.7.0](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.7.0) · Preliminar · 2027-01-01 UTC

- Migración de Windows y Linux de Java a Blood con una vista Tcl/Tk 8.6. Se conservan AppKit en macOS y el contrato de agentes y MCP en los tres sistemas.
- Explorador con índice de nombres y filas visibles, paneles ajustables, pestañas, búsqueda, reemplazo y resaltado por zona visible. Los agentes trabajan en segundo plano.
- Compilaciones independientes por sistema con validación del paquete extraído en Windows y Linux. El servidor MCP arranca desde el nuevo ejecutable. [Instalación y migración](docs/releases/0.7.0.md).

## [0.6.1](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.6.1) · Preliminar · 2027-01-01 UTC

- [MrGreen Cyber](docs/security-harness.md) en el editor de las tres plataformas. Triaje, cronología y remediación con un borrador de solo texto y recuentos locales de Wazuh, Elastic Security y Microsoft Sentinel.
- Servidor MCP por entrada y salida estándar, tres prompts, una herramienta y tres archivos de habilidades incluidos en los paquetes.
- Revisión local de mensajes, archivos, modelos y respuestas. Se bloquean adjuntos sensibles y entregas incompletas entre agentes.
- Pruebas del protocolo sobre los ejecutables, validación de dependencias y controles de compilación. [Notas de la versión](docs/releases/0.6.1.md).

## [0.6.0](https://github.com/mrgreen-hq/bloodcode/releases/tag/v0.6.0) · Preliminar · 2027-01-01 UTC

- Nuevas ediciones para Windows y Linux x64 con entorno Java 21 incluido, búsqueda de archivos, pestañas, resaltado, reemplazo y detección de cambios externos.
- Panel de consultas con ocho modelos de MrGreen y adaptadores para Claude Code, Codex, OpenCode y Antigravity. Clave por tarea en la edición portátil.
- Paquetes verificados en CI, publicación por etiqueta, sumas SHA-256, fuentes del runtime y avisos de terceros.
- Licencia de uso personal, guías de contribución y seguridad. [Notas y límites conocidos](docs/releases/0.6.0.md).

## [0.5.0](https://github.com/mrgreen-hq/bloodcode/pull/1) · 2027-01-01 UTC

- Primera publicación del código de macOS para Apple Silicon a partir de BloodCode 0.4.0.
- Selección de modelos de MrGreen en Claude Code y en la API directa. Acceso a Lite sin clave personal sujeto a disponibilidad del servidor.
