from __future__ import annotations
import random
from typing import Dict

def play_round(player_choice: str) -> Dict[str, str]:
    choices = ['keo', 'bua', 'bao']
    computer_choice = random.choice(choices)
    result = get_result(player_choice, computer_choice)
    return {'result': result, 'player': player_choice, 'computer': computer_choice}

def get_result(player_choice: str, computer_choice: str) -> str:
    if player_choice == computer_choice:
        return 'hoa'
    if player_choice == 'keo' and computer_choice == 'bao' or (player_choice == 'bua' and computer_choice == 'keo') or (player_choice == 'bao' and computer_choice == 'bua'):
        return 'thang'
    return 'thua'
