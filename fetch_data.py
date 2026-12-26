"""Retrieve the challenge release when the CSVs are not supplied locally."""
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from build import SCHEMAS

ROOT=Path(__file__).resolve().parent
URL="https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832535136-tomato_ads_v1.zip"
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
