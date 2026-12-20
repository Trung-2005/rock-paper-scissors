from __future__ import annotations
import json
from pathlib import Path
SCORE_FILE = 'score.json'

def save_score(wins: int, losses: int, draws: int) -> None:
    score_data = {'wins': wins, 'losses': losses, 'draws': draws}
    with Path(SCORE_FILE).open('w', encoding='utf-8') as f:
        json.dump(score_data, f, ensure_ascii=False, indent=2)

def load_score() -> dict:
    if not Path(SCORE_FILE).exists():
        return {'wins': 0, 'losses': 0, 'draws': 0}
    with Path(SCORE_FILE).open('r', encoding='utf-8') as f:
        try:
            return json.load(f)
        except json.JSONDecodeError:
            return {'wins': 0, 'losses': 0, 'draws': 0}
