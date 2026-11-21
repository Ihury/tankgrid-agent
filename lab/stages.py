"""Guarda checkpoints de estágios do treino em `stages/` (meia precisão).

    python -m lab.stages 01_imitacao_020=runs/bc1/snapshots/iter_00020.pt ...

Cada estágio é um `policy.pt` completo no formato de `agent.Agent`, só que
em float16 (metade do tamanho; o agente converte ao carregar). Servem para
rever a evolução: `python -m lab.replay --blue ckpt:stages/<nome>.pt ...`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import torch


def save_stage(name: str, src: str, out_dir="stages") -> Path:
    payload = torch.load(src, map_location="cpu", weights_only=True)
    payload["model"] = {k: v.half() if v.is_floating_point() else v
                        for k, v in payload["model"].items()}
    payload.setdefault("meta", {})
    payload["meta"]["source"] = str(src)
    out = Path(out_dir) / f"{name}.pt"
    out.parent.mkdir(parents=True, exist_ok=True)
    torch.save(payload, out)
    return out


if __name__ == "__main__":
    index_path = Path("stages/index.json")
    index = json.loads(index_path.read_text()) if index_path.exists() else {}
    for item in sys.argv[1:]:
        name, src = item.split("=", 1)
        out = save_stage(name, src)
        index[name] = {"source": src, "file": str(out)}
        print(f"{out} ({out.stat().st_size / 1e6:.1f} MB) <- {src}")
    index_path.write_text(json.dumps(dict(sorted(index.items())), indent=1))
