from datetime import datetime, timezone
import re
import pytest
from exports.filename_utils import build_timestamped_filename
from config.settings import APP_VERSION

@pytest.mark.parametrize('extension', ['xlsx', 'pdf'])
def test_timestamp_istanbul(extension):
    name = build_timestamped_filename('Beefull Fatura', extension, datetime(2026, 12, 18, 11, 35, 12, tzinfo=timezone.utc))
    assert name == f'Beefull_Fatura_20261218_143512.{extension}'
    assert re.search(r'_\d{8}_\d{6}\.(xlsx|pdf)$', name)
    assert not re.search(r'[<>:"/\\|?*]', name)

def test_naive_datetime_rejected():
    with pytest.raises(ValueError):
        build_timestamped_filename('fatura', 'xlsx', datetime(2026, 1, 1))

def test_version():
    assert APP_VERSION == 'v1.1.0'
import ast
from pathlib import Path

def test_all_report_downloads_use_timestamp_helper():
    count = 0
    for path in Path('ui').glob('*.py'):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Attribute) or node.func.attr != 'download_button':
                continue
            filename = next((kw.value for kw in node.keywords if kw.arg == 'file_name'), None)
            if path.name == 'page_tariffs.py':
                continue  # JSON yedekleri bu kapsamın dışındadır.
            assert isinstance(filename, ast.Call) and isinstance(filename.func, ast.Name) and filename.func.id == 'build_timestamped_filename'
            count += 1
    assert count == 6

def test_version_visible_in_app():
    from streamlit.testing.v1 import AppTest
    app = AppTest.from_file(Path(__file__).resolve().parents[1] / 'app.py').run(timeout=60)
    assert not app.exception
    assert any(APP_VERSION in item.value for item in app.markdown)

