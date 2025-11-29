#!/bin/bash

SESSION="bot"

tmux has-session -t $SESSION 2>/dev/null

if [ $? == 0 ]; then
    echo "Desligando o bot..."
    tmux kill-session -t $SESSION
    echo "Bot desligado."
else
    echo "O bot não está rodando."
fi
