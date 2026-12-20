import json
import uuid
from pathlib import Path
import pytest
from tests.qa_support import run_cli

def test_ac_1_1(tmp_path):
    input_data = f'keo\nbao\nn\n'
    result = run_cli(tmp_path, 'play', 'keo', input=input_data)
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert 'result' in output
    assert 'current_score' in output
    assert output['current_score']['wins'] >= 0
    assert output['current_score']['losses'] >= 0
    assert output['current_score']['draws'] >= 0

def test_ac_2_1(tmp_path):
    input_data = f'keo\nkeo\ny\nkeo\nn\n'
    result = run_cli(tmp_path, 'play', 'keo', input=input_data)
    assert result.returncode == 0
    output = json.loads(result.stdout)
    assert 'result' in output
    assert 'current_score' in output
    assert output['current_score']['wins'] >= 0
    assert output['current_score']['losses'] >= 0
    assert output['current_score']['draws'] >= 0

def test_ac_3_1(tmp_path):
    input_data = f'keo\nkeo\ny\nkeo\nn\n'
    result = run_cli(tmp_path, 'play', 'keo', input=input_data)
    assert result.returncode == 0
    score_file = tmp_path / 'score.json'
    assert score_file.exists()
    content = json.loads(score_file.read_text())
    assert 'wins' in content
    assert 'losses' in content
    assert 'draws' in content
    assert content['wins'] >= 0
    assert content['losses'] >= 0
    assert content['draws'] >= 0
    result2 = run_cli(tmp_path, 'view_score')
    assert result2.returncode == 0
    output2 = json.loads(result2.stdout)
    assert output2['score'] == content
