#!/usr/bin/env python3
"""汇总：文件数、总行数、日期范围。

一行命令看这批数据到底攒了多少，用来和三件事对账：
  1. 文件数  ≈ 名单里的股票数（少了就是没跑完）
  2. 总行数  ≈ 文件数 × 平均每年交易日 × 年数 ÷ 复权停牌折扣（明显偏小就是没拿全）
  3. 日期范围 起点应接近你给的起点，终点应接近最近交易日

用法：
    python check.py --out data/daily

依赖：pip install pandas
"""

import argparse
import os
import sys

import pandas as pd


def span(out_dir):
    firsts, lasts, rows, ok = [], [], 0, 0
    for name in os.listdir(out_dir):
        if not name.endswith(".csv.gz"):
            continue
        try:
            d = pd.read_csv(os.path.join(out_dir, name), usecols=["日期"], dtype=str)
        except Exception:
            continue
        if d.empty:
            continue
        ok += 1
        firsts.append(d["日期"].min())
        lasts.append(d["日期"].max())
        rows += len(d)
    return firsts, lasts, rows, ok


def main():
    p = argparse.ArgumentParser(description="统计文件数、总行数、日期范围")
    p.add_argument("--out", default="data/daily")
    p.add_argument("--expect", type=int, default=0,
                   help="预期文件数，例如 5400；填了就能直接看缺口")
    args = p.parse_args()

    if not os.path.isdir(args.out):
        print(f"目录不存在：{args.out}")
        return 2

    names = os.listdir(args.out)
    files = [n for n in names if n.endswith(".csv.gz")]
    parts = [n for n in names if n.endswith(".part")]

    firsts, lasts, rows, ok = span(args.out)
    if not files:
        print(f"{args.out} 里没有 csv.gz 文件")
        return 2
    if not ok:
        print(f"{args.out} 里 {len(files)} 个文件一个都读不出，先跑 audit.py 看原因")
        return 2

    print(f"文件数     {len(files)}" + (f"（可读 {ok}）" if ok != len(files) else ""))
    if args.expect:
        gap = args.expect - len(files)
        print(f"预期        {args.expect}   缺口 {gap}" if gap > 0
              else f"预期        {args.expect}   已齐")
    print(f"总行数     {rows:,}")
    print(f"平均行数   {rows / ok:,.0f} 行/只")
    print(f"日期范围   {min(firsts)} ~ {max(lasts)}")
    if parts:
        print(f"残留 .part {len(parts)} 个，说明上次中途被杀过")

    print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
#（注：内容由AI生成）
