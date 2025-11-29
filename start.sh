#!/bin/bash

SESSION="bot"

# Verifica se a sessão já existe
tmux has-session -t $SESSION 2>/dev/null

if [ $? != 0 ]; then
    echo "Iniciando o bot..."
    tmux new-session -d -s $SESSION "python bot.py"
    echo "Bot iniciado na sessão tmux: $SESSION"
else
    echo "O bot já está rodando na sessão: $SESSION"
fi
