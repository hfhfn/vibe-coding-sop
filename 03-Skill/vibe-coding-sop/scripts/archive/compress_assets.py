#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""飞书文档图片压缩：PNG/JPG -> WebP（保持原分辨率，保证截图文字清晰）。

策略：
    - 截图类图片最怕文字糊，所以**不缩放**，只换格式。
    - WebP q90 在 1:1 查看时文字锐利，体积约为 PNG 的 1/10~1/20。
    - 带透明通道的图（RGBA）保留 alpha。
    - 动图 GIF 转 WebP 动图，保留帧与时长。
    - 压缩后如果反而变大，则保留原图。

用法：
    python compress_assets.py <assets_dir> [--quality 90] [--dry-run]
    python compress_assets.py <assets_dir> --rewrite-md <md_root>   # 同时改写引用
"""
import argparse
import io
import os
import re
import sys
from pathlib import Path

from PIL import Image, ImageSequence

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass


def human(n: int) -> str:
    return "%.1fMB" % (n / 1024 / 1024) if n >= 1024 * 1024 else "%dKB" % (n // 1024)


def compress_static(src: Path, quality: int, dry: bool):
    """返回 (new_bytes, new_ext, note)。不需要压缩时 new_bytes 为 None。"""
    orig_size = src.stat().st_size
    if orig_size < 80 * 1024:
        return None, None, "已足够小，跳过"
    try:
        with Image.open(src) as im:
            im.load()
            has_alpha = im.mode in ("RGBA", "LA", "P")
            if im.mode == "P":
                im = im.convert("RGBA")
            elif im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGB")
            buf = io.BytesIO()
            if im.mode == "RGBA":
                im.save(buf, "WEBP", quality=quality, method=4, alpha_quality=100)
            else:
                im.save(buf, "WEBP", quality=quality, method=4)
    except Exception as e:
        return None, None, "无法读取: %s" % e

    data = buf.getvalue()
    if len(data) >= orig_size:
        return None, None, "压缩后更大，保留原图"
    return data, ".webp", "%s -> %s" % (human(orig_size), human(len(data)))


def compress_gif(src: Path, quality: int):
    orig_size = src.stat().st_size
    frames, durations = [], []
    try:
        with Image.open(src) as im:
            for frame in ImageSequence.Iterator(im):
                frames.append(frame.convert("RGBA").copy())
                durations.append(frame.info.get("duration", 100))
    except Exception as e:
        return None, None, "GIF 读取失败: %s" % e

    if len(frames) < 2:
        return compress_static(src, quality, False)

    buf = io.BytesIO()
    frames[0].save(buf, "WEBP", save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, quality=quality, method=4)
    data = buf.getvalue()
    if len(data) >= orig_size:
        return None, None, "压缩后更大，保留原图"
    return data, ".webp", "动图 %d 帧 %s -> %s" % (len(frames), human(orig_size), human(len(data)))


def main(argv=None):
    ap = argparse.ArgumentParser(description="飞书图片压缩为 WebP")
    ap.add_argument("assets", help="assets 目录")
    ap.add_argument("--quality", type=int, default=90, help="WebP 质量（默认 90）")
    ap.add_argument("--dry-run", action="store_true", help="只统计，不写文件")
    ap.add_argument("--rewrite-md", default=None, help="同时改写该目录下所有 md 的图片引用")
    args = ap.parse_args(argv)

    root = Path(args.assets)
    if not root.is_dir():
        print("[错误] 目录不存在: %s" % root)
        return 2

    files = [p for p in root.iterdir() if p.is_file() and p.suffix.lower() in (".png", ".jpg", ".jpeg", ".gif", ".bmp")]
    before = sum(p.stat().st_size for p in files)
    print("== 处理 %d 个文件，原始体积 %s ==" % (len(files), human(before)))

    mapping = {}   # 原文件名 -> 新文件名
    after = 0
    converted = skipped = 0

    for p in sorted(files):
        ext = p.suffix.lower()
        if ext == ".gif":
            data, new_ext, note = compress_gif(p, args.quality)
        else:
            data, new_ext, note = compress_static(p, args.quality, args.dry_run)

        if data is None:
            after += p.stat().st_size
            skipped += 1
            continue

        converted += 1
        new_name = p.stem + new_ext
        mapping[p.name] = new_name
        if not args.dry_run:
            (root / new_name).write_bytes(data)
            p.unlink()
        after += len(data)

    print("  转换 %d 个，跳过 %d 个" % (converted, skipped))
    print("  体积: %s -> %s（节省 %.0f%%）"
          % (human(before), human(after), 100 * (1 - after / before) if before else 0))

    if mapping and args.rewrite_md:
        md_root = Path(args.rewrite_md)
        pat = re.compile(r"(assets/)([A-Za-z0-9_\-]+)\.(png|jpg|jpeg|gif|bmp)", re.IGNORECASE)
        changed_files = 0
        changed_refs = 0
        for md in md_root.rglob("*.md"):
            text = md.read_text(encoding="utf-8")
            def repl(m):
                old = "%s.%s" % (m.group(2), m.group(3))
                if old in mapping:
                    return m.group(1) + mapping[old]
                return m.group(0)
            new_text = pat.sub(repl, text)
            if new_text != text:
                if not args.dry_run:
                    md.write_text(new_text, encoding="utf-8")
                changed_files += 1
                changed_refs += sum(1 for a, b in zip(text.splitlines(), new_text.splitlines()) if a != b)
        print("  改写 md: %d 个文件" % changed_files)

    if args.dry_run:
        print("\n（dry-run，未写入任何文件）")
    return 0


if __name__ == "__main__":
    sys.exit(main())
