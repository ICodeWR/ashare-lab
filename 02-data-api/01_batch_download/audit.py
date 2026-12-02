#!/usr/bin/env python3
"""校验：每只票的首根日期和行数。

下载跑完先跑这个，别急着拼大表。「文件都在」和「数据都全」是两件事，
这一段测的是后者：接口可能只回了一段，脚本照样不报错。

用法：
    python audit.py --out data/daily --start 20160101

依赖：pip install pandas
"""

import argparse
import os
import sys

import pandas as pd


def scan(out_dir):
    """扫一遍目录，返回每只票的 代码 / 首根 / 末根 / 行数。读不出的文件单独返回。"""
    rows = []
    broken = []
    for name in sorted(os.listdir(out_dir)):
        if not name.endswith(".csv.gz"):
            continue
        path = os.path.join(out_dir, name)
        code = name.split(".")[0]
        try:
            d = pd.read_csv(path, usecols=["日期"], dtype=str)
            if d.empty:
                broken.append((code, "空表"))
                continue
            rows.append({
                "code": code,
                "first": d["日期"].min(),
                "last": d["日期"].max(),
                "rows": len(d),
            })
        except Exception as e:
            broken.append((code, f"读不出：{type(e).__name__}"))
    return pd.DataFrame(rows), broken


def main():
    p = argparse.ArgumentParser(description="校验首根日期与行数")
    p.add_argument("--out", default="data/daily")
    p.add_argument("--start", default="20160101", help="下载时用的起点，YYYYMMDD")
    p.add_argument("--min-rows", type=int, default=100)
    p.add_argument("--late-days", type=int, default=20,
                   help="首根比起点晚多少天算可疑；剩下的要靠上市日期分清")
    p.add_argument("--stale-days", type=int, default=30,
                   help="末根比全库最晚日期早多少天算可疑（停牌 / 退市）")
    p.add_argument("--top", type=int, default=10, help="每类最多列几行")
    args = p.parse_args()

    if not os.path.isdir(args.out):
        print(f"目录不存在：{args.out}")
        return 2

    t, broken = scan(args.out)
    if t.empty:
        print(f"{args.out} 里没有 csv.gz 文件")
        return 2

    print(f"文件数 {len(t)}   总行数 {t['rows'].sum():,}   "
          f"日期范围 {t['first'].min()} ~ {t['last'].max()}")

    bad = 0

    short = t[t["rows"] < args.min_rows].sort_values("rows")
    if len(short):
        bad += len(short)
        print(f"\n行数不足 {args.min_rows}：{len(short)} 只，重跑这几只")
        print(short.head(args.top).to_string(index=False))

    late_cut = pd.Timestamp(args.start) + pd.Timedelta(days=args.late_days)
    late = t[pd.to_datetime(t["first"]) > late_cut].sort_values("first")
    if len(late):
        print(f"\n首根晚于 {late_cut.date()}：{len(late)} 只")
        print("  新增两千多只本来就是 2016 年之后上市的，这类首根晚是对的。")
        print("  抽三只去查上市日期：上市在前、首根在后，才是接口只回了一段。")
        print(late.head(args.top).to_string(index=False))

    ref = pd.Timestamp(t["last"].max())
    stale_cut = ref - pd.Timedelta(days=args.stale_days)
    stale = t[pd.to_datetime(t["last"]) < stale_cut].sort_values("last")
    if len(stale):
        print(f"\n末根早于 {stale_cut.date()}：{len(stale)} 只")
        print("  长期停牌或已退市都会这样，属于已知信息，不算下载失败。")
        print(stale.head(args.top).to_string(index=False))

    if broken:
        bad += len(broken)
        print(f"\n读不出的文件：{len(broken)} 个，直接删掉重跑")
        for code, why in broken[: args.top]:
            print(f"  {code}  {why}")

    parts = [n for n in os.listdir(args.out) if n.endswith(".part")]
    if parts:
        print(f"\n残留 .part 临时文件：{len(parts)} 个（上次跑到一半被杀）")
        print("  它们不会被当成已完成，重跑会自动覆盖，也可以直接删。")

    print()
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
#（注：内容由AI生成）
