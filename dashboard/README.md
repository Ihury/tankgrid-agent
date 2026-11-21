# Painel

Página estática de acompanhamento do treino.

- `index.html` — a página (abre direto do disco ou por `python3 -m http.server --directory dashboard`).
- `data.js` — gerado por `python -m lab.dashboard` a partir de `runs/` e de `notes.json`.
- `notes.json` — texto mantido à mão: etapas, decisões, medidas avulsas, vídeos e pendências.
- `media/` — cópia dos vídeos listados em `notes.json`.

Versão publicada: https://claude.ai/artifact/ELzqLWvtxdnJSWnn6jiBUb
(artifact `6c119346-f2dd-4dc5-acdf-6a9817f3af90`; republicar `data.js` e vídeos novos a cada atualização).
