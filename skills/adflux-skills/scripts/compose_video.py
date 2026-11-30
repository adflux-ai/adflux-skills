#!/usr/bin/env python3
"""视频拼接：把 2~5 段本人视频按顺序拼成一条（免费，不扣积分）。"""

import argparse

import _client as client


def parse_segment(value):
    parts = value.split(":")
    if len(parts) != 3:
        raise argparse.ArgumentTypeError("片段格式应为 materialId:trimStart:trimEnd，如 123:0:3")
    try:
        material_id = int(parts[0])
        trim_start = float(parts[1])
        trim_end = float(parts[2])
    except ValueError:
        raise argparse.ArgumentTypeError("materialId 需为整数，trimStart / trimEnd 需为数字") from None
    if material_id <= 0:
        raise argparse.ArgumentTypeError("materialId 必须为正整数")
    if trim_start < 0 or trim_end <= trim_start:
        raise argparse.ArgumentTypeError("需满足 trimStart >= 0 且 trimEnd > trimStart")
    return {"materialId": material_id, "trimStart": trim_start, "trimEnd": trim_end}


def main():
    parser = argparse.ArgumentParser(description="adflux 视频拼接（免费，不扣积分）")
    parser.add_argument("--segment", action="append", required=True, type=parse_segment,
                        metavar="ID:START:END",
                        help="拼接片段，按传入顺序拼接，2~5 段；如 --segment 123:0:3 --segment 456:0:2")
    parser.add_argument("--normalize", action="store_true",
                        help="统一分辨率 / 帧率 / 音轨后重编码；素材分辨率不一致时必须加")
    parser.add_argument("--dry-run", action="store_true", help="只打印请求，不发网络请求")
    args = parser.parse_args()

    if not 2 <= len(args.segment) <= 5:
        parser.error("--segment 需传 2~5 段")

    payload = {"segments": args.segment}
    if args.normalize:
        payload["normalize"] = True

    data = client.request("POST", "/video/compose", payload, dry_run=args.dry_run)
    if data is None:
        return
    client.emit(data)


if __name__ == "__main__":
    client.run(main)
