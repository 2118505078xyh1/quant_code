from pathlib import Path

dir = Path(__file__).parent
# for file in dir.glob("*.csv"):
#     file.unlink()
for suffix in ["*.csv", "*.html", "*.png", "*.txt"]:
    for file in dir.glob(suffix):
        file.unlink()
