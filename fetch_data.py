"""Retrieve the challenge release when the CSVs are not supplied locally."""
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from build import SCHEMAS

ROOT=Path(__file__).resolve().parent
URL="https://github.com/neeraj0786/aiopen-r2-datasets/releases/download/tomato-ads-v1/tomato_ads_v1.zip"
target=ROOT/"data"
target.mkdir(exist_ok=True)
if not all((target/f"{t}.csv").is_file() for t in SCHEMAS):
    with tempfile.TemporaryDirectory() as directory:
        archive=Path(directory)/"data.zip"
        urllib.request.urlretrieve(URL,archive)
        with zipfile.ZipFile(archive) as zipped:
            for table in SCHEMAS:
                filename=f"{table}.csv"
                matches=[name for name in zipped.namelist() if Path(name).name==filename]
                if len(matches)!=1:
                    raise RuntimeError(f"Expected one {filename} in release")
                with zipped.open(matches[0]) as source,(target/filename).open("wb") as destination:
                    shutil.copyfileobj(source,destination)
