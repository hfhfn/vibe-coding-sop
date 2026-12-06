# 资料整理工具

这三个脚本是整理 `04-原始资料` 时用的，可以复用。

## compress_assets.py —— 图片批量压缩

把 PNG/JPG 批量转成 WebP，**保持原分辨率**（截图类图片最怕缩放导致文字糊）。

```bash
python compress_assets.py <assets_dir> --quality 90
python compress_assets.py <assets_dir> --dry-run
python compress_assets.py <assets_dir> --quality 90 --rewrite-md <md_root>
```

策略：
- 原分辨率不变，只换格式。WebP q90 在 1:1 查看时文字锐利。
- 小于 80KB 的图跳过（不值得压）。
- 压缩后反而变大的，保留原图。
- RGBA 保留透明通道；GIF 转 WebP 动图保留帧与时长。
- `--rewrite-md` 会同步改写 Markdown 里的图片引用。

实测：381 张截图 187MB → 40MB（降 79%），分辨率 100% 保留，文字无可见差异。

## upload_feishu.py —— 批量上传到 Hugging Face

用 `create_commit` 批量接口一次提交多个文件，比 `upload_folder` 逐个上传快得多，也不容易在大量小文件时卡住。

```bash
python upload_feishu.py --dry-run
python upload_feishu.py
```

关键点：`path_in_repo` 必须带目录前缀，否则文件会散落在仓库根目录。

## verify_upload.py —— 上传完整性校验

对照本地目录和远端文件列表，报告缺失、多余，并抽样比对文件大小。

```bash
python verify_upload.py
```

## 教训

第一次上传时 `path_in_repo` 少写了 `vibe_coding飞书文档/` 前缀，569 个文件全部落在仓库根目录。**上传后一定要跑校验脚本**，不要只看进度条到 100%。

另外，`upload_folder` 在大目录（500+ 小文件）上容易长时间无输出，看起来像卡死，实际可能还在传。用批量 `create_commit` 更可控。
