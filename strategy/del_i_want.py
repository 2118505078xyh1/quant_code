from pathlib import Path

dir = Path(__file__).parent
for suffix in ["*.csv", "*.html", "*.png"]:
    for file in dir.glob(suffix):  # rglob("*.csv")子目录下所有对应文件
        file.unlink()
print("over")
