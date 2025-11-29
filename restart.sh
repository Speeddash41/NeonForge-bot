#!/bin/bash

SESSION="bot"

tmux has-session -t $SESSION 2>/dev/null

if [ $? == 0 ]; then
    echo "Reiniciando bot..."
    tmux kill-session -t $SESSION
    tmux new-session -d -s $SESSION "python bot.py"
    echo "Bot reiniciado."
else
    echo "Bot não estava rodando. Iniciando agora..."
    tmux new-session -d -s $SESSION "python bot.py"
fi
