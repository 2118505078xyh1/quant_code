# 正常提交和推送代码
"""
git rm --cached data/quant_data.duckdb

echo "data/quant_data.duckdb" >> .gitignore

git filter-repo --path data/quant_data.duckdb --invert-paths

git remote add origin https://github.com/2118505078xyh1/quant_code.git
git remote set-url origin https://github.com/2118505078xyh1/quant_code.git

git add .gitignore

git add clawler
git add core
git add draw
git add factor_calculation
git add git
git add stock_chose
git add stock_gain
git add ui

git add .
git commit -m "✨ 更新项目代码（不包含忽略文件）2025/7/27"
git push origin main

"""



