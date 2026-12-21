<div align="center">

# projects-hub

**个人项目集合 · 单仓库多项目 · 开箱即用**

![Python 3.12](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![Django 4.2](https://img.shields.io/badge/Django-4.2-092E20?logo=django&logoColor=white)
![Vue 3](https://img.shields.io/badge/Vue-3-4FC08D?logo=vuedotjs&logoColor=white)
![MySQL 8.0](https://img.shields.io/badge/MySQL-8.0-4479A1?logo=mysql&logoColor=white)

</div>

一个仓库，收纳多个可独立运行的项目。每个项目独占目录、自带依赖与文档，clone 后按各自 README 即可启动。

## 项目一览

| 项目 | 简介 | 技术栈 | 文档 |
|---|---|---|---|
| 记账平台 | 多账号记账，账单隔离 + 统计 + 授权 | Django 4.2 · Vue 3 · MySQL | [README](ledger-platform/README.md) |

## 界面预览

以记账平台为例，首页概览、账单明细与查询统计：

| 首页概览 | 账单管理 |
|:---:|:---:|
| ![首页概览](docs/screenshots/02-dashboard.png) | ![账单管理](docs/screenshots/03-bills.png) |

![查询统计](docs/screenshots/05-stats-query.png)

<details>
<summary>更多页面（消费分析 / 每月汇总 / 账单分类 / 人员管理 / 角色授权 / 登录）</summary>

| 消费分析 | 每月汇总 |
|:---:|:---:|
| ![消费分析](docs/screenshots/04-analysis.png) | ![每月汇总](docs/screenshots/06-stats-monthly.png) |

| 账单分类 | 人员管理 |
|:---:|:---:|
| ![账单分类](docs/screenshots/07-categories.png) | ![人员管理](docs/screenshots/08-persons.png) |

| 角色授权 | 登录 |
|:---:|:---:|
| ![角色授权](docs/screenshots/09-role-grants.png) | ![登录](docs/screenshots/01-login.png) |

</details>

## 快速开始

```bash
git clone https://github.com/stitch-top/projects-hub.git
cd projects-hub/ledger-platform
```

环境安装、建库与完整部署步骤见 [记账平台 README](ledger-platform/README.md)。

## 目录结构

```
projects-hub/
├── docs/screenshots/      # 界面预览截图
├── ledger-platform/       # 记账平台（自带 README）
│   ├── backend/           # Django 后端
│   ├── frontend/          # Vue 3 前端
│   └── *.bat / *.ps1      # 启停脚本
├── .gitignore             # 全仓忽略规则
└── README.md              # 本文件
```

## 关于

- 私有仓库：密钥、`.env`、上传文件与构建产物不入库，只提交 `.env.example` 与依赖锁文件。
- 每个项目可独立部署，环境版本、下载地址与完整步骤见其 README。

---

<sub>持续更新 · 新项目在「项目一览」追加一行即可。</sub>
