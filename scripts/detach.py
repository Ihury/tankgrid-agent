"""Roda um comando em sessão própria, desligado do terminal que o lançou
(sobrevive se o aplicativo ou o terminal fechar). Saída vai para o arquivo.

    python scripts/detach.py logs/saida.log comando arg1 arg2 ...
"""
import os
import sys

log, cmd = sys.argv[1], sys.argv[2:]
if os.fork():
    sys.exit(0)
os.setsid()
fd = os.open(log, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644)
os.dup2(fd, 1)
os.dup2(fd, 2)
os.dup2(os.open(os.devnull, os.O_RDONLY), 0)
os.execvp(cmd[0], cmd)
