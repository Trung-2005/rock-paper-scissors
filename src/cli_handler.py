from __future__ import annotations
import json
import sys
import argparse
from src.game_engine import play_round
from src.score_manager import load_score, save_score

def main() -> int:
    parser = argparse.ArgumentParser(description='Chơi kéo búa bao')
    subparsers = parser.add_subparsers(dest='command')
    play_parser = subparsers.add_parser('play', help='Chơi một ván')
    play_parser.add_argument('player_choice', choices=['keo', 'bua', 'bao'], help='Lựa chọn của người chơi')
    subparsers.add_parser('view_score', help='Xem tỉ số hiện tại')
    subparsers.add_parser('reset_score', help='Đặt lại tỉ số')
    args = parser.parse_args()
    if args.command == 'play':
        result = play_round(args.player_choice)
        score = load_score()
        if result['result'] == 'thang':
            score['wins'] += 1
        elif result['result'] == 'thua':
            score['losses'] += 1
        elif result['result'] == 'hoa':
            score['draws'] += 1
        save_score(score['wins'], score['losses'], score['draws'])
        print(json.dumps({'result': result['result'], 'current_score': {'wins': score['wins'], 'losses': score['losses'], 'draws': score['draws']}}, ensure_ascii=False))
        return 0
    elif args.command == 'view_score':
        score = load_score()
        print(json.dumps({'score': score}, ensure_ascii=False))
        return 0
    elif args.command == 'reset_score':
        save_score(0, 0, 0)
        print(json.dumps({'ok': True}, ensure_ascii=False))
        return 0
    else:
        parser.print_help()
        return 1
if __name__ == '__main__':
    sys.exit(main())
