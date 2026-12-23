"""Downloads the public celebrity face set and unpacks it to data/eval/<number>/<n>.jpg.

Names are replaced by numbers. Use for measurement only, never to enrol anyone.
"""

import urllib.request
from pathlib import Path

import pyarrow.parquet as pq

URL = (
    "https://huggingface.co/datasets/fptudsc/face-celeb-vietnamese/resolve/main/"
    "data/train-00000-of-00001-e97e83ad56524b9c.parquet"
)
DATA = Path(__file__).resolve().parent.parent / "data"


def main() -> None:
    DATA.mkdir(exist_ok=True)
    source = DATA / "vietnamese_celebrities.parquet"
    if not source.exists():
        urllib.request.urlretrieve(URL, source)
    rows = pq.read_table(source).to_pylist()
    numbers = {label: i for i, label in enumerate(sorted({r["label"] for r in rows}))}
    for n, row in enumerate(rows):
        folder = DATA / "eval" / f"{numbers[row['label']]:04d}"
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{n:05d}.jpg").write_bytes(row["image"]["bytes"])
    print(f"{len(rows)} ảnh, {len(numbers)} người -> {DATA / 'eval'}")


if __name__ == "__main__":
    main()
