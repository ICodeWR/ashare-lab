#!/usr/bin/env python3
"""批量拉 A 股日线，断了能接着跑。

用法：
    python download.py --limit 10                          # 先跑 10 只，确认能落盘
    python download.py                                     # 全量，默认 8 并发
    python download.py --workers 12 --start 20180101       # 改并发、改起点

依赖：pip install akshare pandas

四个机制：
  1. 一只票一个文件，文件名就是代码：data/daily/600519.csv.gz
  2. 文件在就跳过——断点续传只有这一行判断
  3. 先写 .part 再 os.replace 原子落盘，半截文件不会被当成完成
  4. 失败退避重试，仍失败就不写文件，下次重跑自然补上
"""

import argparse
import os
import random
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

import akshare as ak


def pull(code, out_dir, start, end, retries, base_sleep, min_rows):
    """拉一只票。返回 (代码, 状态)，状态分 ok / skip / empty / short / fail。"""
    path = os.path.join(out_dir, f"{code}.csv.gz")
    if os.path.exists(path):
        return code, "skip"

    for i in range(retries):
        try:
            df = ak.stock_zh_a_hist(
                symbol=code,
                period="daily",
                start_date=start,
                end_date=end,
                adjust="qfq",
            )
            if df is None or df.empty:
                return code, "empty"      # 停牌 / 退市 / 代码不对
            if len(df) < min_rows:
                return code, "short"      # 行数太短，多半没拿全
            tmp = path + ".part"
            df.to_csv(tmp, index=False, compression="gzip")
            os.replace(tmp, path)         # 原子落盘，不留残缺文件
            return code, "ok"
        except Exception:
            time.sleep(base_sleep * (i + 1) + random.random())
    return code, "fail"


def main():
    p = argparse.ArgumentParser(description="批量拉 A 股日线，支持断点续传")
    p.add_argument("--out", default="data/daily", help="输出目录，一只票一个 csv.gz")
    p.add_argument("--start", default="20160101", help="起始日期 YYYYMMDD")
    p.add_argument("--end", default="20261201", help="结束日期 YYYYMMDD")
    p.add_argument("--workers", type=int, default=8,
                   help="并发数；8-12 最稳，20 以上开始回空表或断开")
    p.add_argument("--limit", type=int, default=0,
                   help="只跑前 N 只，0 为全量；第一次跑填 10")
    p.add_argument("--retries", type=int, default=3, help="单只重试次数")
    p.add_argument("--base-sleep", type=float, default=1.5, help="退避基数（秒）")
    p.add_argument("--min-rows", type=int, default=100, help="行数低于此值判为没拿全")
    args = p.parse_args()

    os.makedirs(args.out, exist_ok=True)

    codes = ak.stock_info_a_code_name()["code"].tolist()
    if args.limit:
        codes = codes[: args.limit]
    print(f"待拉 {len(codes)} 只，并发 {args.workers}，输出 {args.out}")

    t0 = time.time()
    stat = {}
    todo = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(pull, c, args.out, args.start, args.end,
                        args.retries, args.base_sleep, args.min_rows)
            for c in codes
        ]
        for n, f in enumerate(as_completed(futures), 1):
            code, st = f.result()
            stat[st] = stat.get(st, 0) + 1
            if st in ("fail", "short"):
                todo.append((code, st))
            if n % 500 == 0 or n == len(codes):
                print(f"{n}/{len(codes)}  {time.time() - t0:.0f}s  {stat}")

    print(f"\n完成，用时 {time.time() - t0:.0f} 秒：{stat}")
    if todo:
        print("这几只需要单独重跑：")
        for code, st in todo[:20]:
            print(f"  {code}  {st}")
        if len(todo) > 20:
            print(f"  ……共 {len(todo)} 只")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
#（注：内容由AI生成）
