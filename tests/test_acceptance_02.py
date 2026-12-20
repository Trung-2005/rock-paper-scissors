import json
import pytest
from pathlib import Path
from tests.qa_support import run_cli

def test_ac_4_1_xem_ti_so(*, tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    (tmp_path / 'score.json').touch()
    result = run_cli(tmp_path, 'view_score')
    assert result.returncode == 0
    score_data = json.loads(result.stdout)
    assert 'score' in score_data
    assert 'wins' in score_data['score']
    assert 'losses' in score_data['score']
    assert 'draws' in score_data['score']

def test_ac_5_1_dat_lai_ti_so(*, tmp_path):
    tmp_path.mkdir(parents=True, exist_ok=True)
    sample_data = {'wins': 5, 'losses': 3, 'draws': 2}
    (tmp_path / 'score.json').write_text(json.dumps(sample_data))
    result = run_cli(tmp_path, 'reset_score')
    assert result.returncode == 0
    reset_data = json.loads(result.stdout)
    assert reset_data['ok'] is True
    updated_data = json.loads((tmp_path / 'score.json').read_text())
    assert updated_data['wins'] == 0
    assert updated_data['losses'] == 0
    assert updated_data['draws'] == 0
