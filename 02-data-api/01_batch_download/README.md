# 01_batch_download

A 股日线批量下载：一只票一个文件，断了能接着跑。文章配套脚本。

先装依赖：

pip install akshare pandas

## 执行顺序

1. python download.py --limit 10 —— 先跑 10 只，确认能落盘
2. python audit.py --out data/daily —— 查首根日期和行数
3. python check.py --out data/daily --expect 5400 —— 对账文件数、总行数、日期范围

10 只确认无误后，去掉 --limit 跑全量。
