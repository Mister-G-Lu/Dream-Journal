"""Load the exact historical reports preserved in the review archive."""
from pathlib import Path
from zipfile import ZipFile


def read_review_history(name):
    archive = Path(__file__).resolve().parents[1] / 'reports/archive/l2-l4-review-history.zip'
    with ZipFile(archive) as history:
        return history.read(name).decode('utf-8')
