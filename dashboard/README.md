# Painel

Página estática de acompanhamento do treino.

- `index.html` — a página (abre direto do disco ou por `python3 -m http.server --directory dashboard`).
- `data.js` — gerado por `python -m lab.dashboard` a partir de `runs/` e de `notes.json`.
- `notes.json` — texto mantido à mão: etapas, decisões, medidas avulsas, vídeos e pendências.
- `media/` — cópia dos vídeos listados em `notes.json`.
