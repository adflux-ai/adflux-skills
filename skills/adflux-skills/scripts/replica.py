#!/usr/bin/env python3
"""爆款复刻：费用预估 / 提交 / 父任务详情（可轮询、下载）/ 父任务分页。"""

import argparse
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from pathlib import Path

import _client as client

TERMINAL_STATUSES = {"SUCCESS", "PARTIAL_SUCCESS", "FAILED"}
DOWNLOAD_TIMEOUT = 300
MIN_TARGET_SEC = 1
MAX_TARGET_SEC = 60


def normalize_time(value, end=False):
    """纯日期补齐时分秒，避免 --end 2026-11-25 漏掉当天数据。"""
    if not value:
        return None
    text = value.strip()
    if len(text) == 10:
        return text + (" 23:59:59" if end else " 00:00:00")
    return text


def _clean(value):
    return {key: item for key, item in value.items() if item is not None}


def build_video_config(args):
    config = _clean({
        "resolution": args.resolution,
        "aspectRatio": args.aspect_ratio,
        "duration": args.duration,
        "generateAudio": False if args.no_audio else None,
        "watermark": True if args.watermark else None,
    })
    return config or None


def build_payload(args, include_client_request_id=True):
    payload = _clean({
        "clientRequestId": args.client_request_id if include_client_request_id else None,
        "sourceVideoMaterialId": args.source_video_id,
        "productImageMaterialIds": args.product_image_id or None,
        "prompt": args.prompt,
        "targetDurationSec": args.target_duration,
        "videoModelCode": args.model,
        "videoConfig": build_video_config(args),
    })
    return payload


def validate_generate_args(parser, args):
    if args.source_video_id is None:
        parser.error("--source-video-id 不能为空（源视频先 upload.py 上传）")
    if not args.model:
        parser.error("--model 不能为空（先用 list_models.py --type video 获取）")
    if not args.resolution:
        parser.error("--resolution 不能为空，取值以模型 capabilities.resolution 为准")
    if args.target_duration is not None and not MIN_TARGET_SEC <= args.target_duration <= MAX_TARGET_SEC:
        parser.error("--target-duration 必须在 %d~%d 秒之间" % (MIN_TARGET_SEC, MAX_TARGET_SEC))
    if args.duration is not None and args.duration <= 0:
        parser.error("--duration 必须大于 0")


def validate_page_args(parser, args):
    if args.task_no:
        parser.error("--page 模式不支持 --task-no，按任务详情请用 --detail")


def build_page_query(args):
    query = {"pageNo": args.page_no, "pageSize": args.page_size}
    if args.status:
        query["status"] = args.status
    start = normalize_time(args.start)
    end = normalize_time(args.end, end=True)
    if start:
        query["createTimeStart"] = start
    if end:
        query["createTimeEnd"] = end
    return query


def fetch_detail(task_no, dry_run=False):
    query = urllib.parse.urlencode({"taskNo": task_no})
    return client.request("GET", "/video/replica/detail?" + query, dry_run=dry_run)


def download_items(data, output_dir):
    """把 items[].videoUrl 下载到本地，并在每条 item 上写入 localPath。"""
    directory = Path(output_dir).expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    for item in data.get("items") or []:
        url = item.get("videoUrl")
        if not url:
            continue
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "adflux-skill/1"})
            with urllib.request.urlopen(request, timeout=DOWNLOAD_TIMEOUT) as response:
                content = response.read()
            suffix = Path(urllib.parse.urlparse(url).path).suffix or ".mp4"
            index = item.get("index")
            name = "%02d%s" % ((index if isinstance(index, int) else 0) + 1, suffix)
            destination = directory / name
            destination.write_bytes(content)
            item["localPath"] = str(destination)
        except (urllib.error.URLError, OSError) as exc:
            item["downloadError"] = str(exc)


def run_detail(parser, args):
    if not args.task_no:
        parser.error("--detail 需要 --task-no")
    if not args.watch:
        data = fetch_detail(args.task_no, dry_run=args.dry_run)
        if data is None:
            return
        if args.download:
            download_items(data, args.download)
        client.emit(data)
        return

    started = time.time()
    while True:
        data = fetch_detail(args.task_no, dry_run=args.dry_run)
        if data is None:
            return
        elapsed = time.time() - started
        if data.get("status") in TERMINAL_STATUSES:
            if args.download:
                download_items(data, args.download)
            client.emit(data)
            return
        if elapsed >= args.max_wait:
            client.emit(data)
            print('{"error": "等待超时，父任务仍在执行，可稍后重新查询"}', file=sys.stderr)
            sys.exit(1)
        # 父任务包含文本拆镜 + 逐段视频，前 60 秒每 5 秒一次，之后每 15 秒一次
        time.sleep(5 if elapsed < 60 else 15)


def run_page(parser, args):
    validate_page_args(parser, args)
    query = build_page_query(args)
    data = client.request("GET", "/video/replica/page?" + urllib.parse.urlencode(query),
                          dry_run=args.dry_run)
    if data is None:
        return
    client.emit(data)


def run_generate(parser, args):
    validate_generate_args(parser, args)
    if args.estimate:
        data = client.request("POST", "/video/replica/estimate",
                              build_payload(args, include_client_request_id=False),
                              dry_run=args.dry_run)
        if data is None:
            return
        client.emit(data)
        return

    generated = False
    if not args.client_request_id:
        # 自动生成幂等键并随结果返回；重试时必须原样传给 --client-request-id
        args.client_request_id = "replica-" + uuid.uuid4().hex
        generated = True
    data = client.request("POST", "/video/replica/generate", build_payload(args),
                          dry_run=args.dry_run)
    if data is None:
        return
    if generated:
        data["clientRequestId"] = args.client_request_id
    client.emit(data)


def main():
    parser = argparse.ArgumentParser(description="adflux 爆款复刻（预估 / 提交 / 父任务详情 / 分页）")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--estimate", action="store_true", help="只做费用与段数预估，不提交任务")
    mode.add_argument("--detail", action="store_true", help="查询父任务详情（可配合 --watch / --download）")
    mode.add_argument("--page", action="store_true", help="分页查询父任务")

    parser.add_argument("--source-video-id", type=int, metavar="ID",
                        help="源视频素材 ID（预估 / 提交必填；先 upload.py 上传）")
    parser.add_argument("--product-image-id", action="append", type=int, metavar="ID",
                        help="产品图素材 ID，可重复；数量不超过模型 capabilities.maxImageCount")
    parser.add_argument("--prompt", help="用户诉求，可空；空则按原片完整复刻")
    parser.add_argument("--target-duration", type=int, metavar="SEC",
                        help="目标成片时长（秒）1~60；缺省取源视频素材时长")
    parser.add_argument("--model", help="视频模型编码，先用 list_models.py --type video 获取")
    parser.add_argument("--resolution", help="分辨率，取值以模型 capabilities.resolution 为准")
    parser.add_argument("--aspect-ratio", help="画面比例，默认 9:16")
    parser.add_argument("--duration", type=int, help="单段视频时长档位（秒），默认 5；最终以每段源时间轴解析时长为准")
    parser.add_argument("--no-audio", action="store_true", help="不生成音频（默认生成）")
    parser.add_argument("--watermark", action="store_true", help="添加水印")
    parser.add_argument("--client-request-id", metavar="ID",
                        help="幂等键（1~64 位字母数字下划线短横线）；提交时省略会自动生成并随结果返回，重试需复用")

    parser.add_argument("--task-no", help="父任务编号（--detail 必填）")
    parser.add_argument("--watch", action="store_true", help="--detail 时轮询直到父任务终态或超时")
    parser.add_argument("--max-wait", type=int, default=1800, help="--watch 的最长等待秒数，默认 1800")
    parser.add_argument("--download", metavar="DIR",
                        help="--detail 时把已转存的 items[].videoUrl 下载到该目录，并返回 localPath")
    parser.add_argument("--status", choices=["PENDING", "TEXT_RUNNING", "TEXT_DONE", "VIDEO_RUNNING",
                                             "SUCCESS", "PARTIAL_SUCCESS", "FAILED"],
                        help="--page 时按父任务状态筛选")
    parser.add_argument("--page-no", type=int, default=1, help="--page 页码，默认 1")
    parser.add_argument("--page-size", type=int, default=10, help="--page 每页条数，默认 10，最大 200")
    parser.add_argument("--start", help="--page 创建时间开始：yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss")
    parser.add_argument("--end", help="--page 创建时间结束：yyyy-MM-dd 或 yyyy-MM-dd HH:mm:ss")
    parser.add_argument("--dry-run", action="store_true", help="只打印请求，不发网络请求")
    args = parser.parse_args()

    if args.detail:
        run_detail(parser, args)
    elif args.page:
        run_page(parser, args)
    else:
        run_generate(parser, args)


if __name__ == "__main__":
    client.run(main)
