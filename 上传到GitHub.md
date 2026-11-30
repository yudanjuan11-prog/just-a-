# 上传到 GitHub

## 先在电脑运行

打开终端，进入本项目文件夹，按 README 的快速开始安装运行。试用检索、指标对比；需要 AI 回答时配置自己的 API。

## 推荐：GitHub 网页上传

1. 登录 GitHub，点击右上角“+”→“New repository”。
2. Repository name 填 `FinEvidence`，描述可填“Evidence-grounded financial document research assistant”。
3. 选择 Public 展示给招聘方；不要额外勾选自动生成 README、许可证或 .gitignore，因为项目已包含。
4. 创建后点击“uploading an existing file”，上传本文件夹中的源码、README、requirements、LICENSE、tests 和 sample_data。保持文件夹层级；不要上传整个压缩包替代源码。
5. 不上传 `.venv`、密钥、缓存和私人材料。提交信息填 `Initial FinEvidence MVP`，点击 Commit changes。
6. 在仓库 About 添加项目介绍，在 README 后续补充真实运行截图与演示视频。

## 或使用终端

在 GitHub 建好空仓库后，在本项目目录执行（替换 YOUR_NAME）：

```bash
git init
git add .
git commit -m "Initial FinEvidence MVP"
git branch -M main
git remote add origin https://github.com/YOUR_NAME/FinEvidence.git
git push -u origin main
```

首次推送可能要求浏览器登录或配置 GitHub 身份验证。不要把账号密码或 token 写进代码。

发布前先阅读 README 中的当前限制。简历描述应写已经实现并测过的功能，不写尚未完成的自动表格提取或准确率。
