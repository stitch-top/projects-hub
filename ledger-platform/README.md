# 记账平台 · Ledger Platform

多账号、按角色授权、账单按创建人隔离的记账平台。  
后端 Django 4.2 + DRF + MySQL 8.0（3366），前端 Vue 3 + Vite + Element Plus + ECharts。  
**部署全程不需要 Docker**。

## 1. 环境准备

| 项 | 版本 | 下载 |
|---|---|---|
| Python | 3.8–3.12 | [Anaconda](https://www.anaconda.com/download) · [3.12 x64](https://www.python.org/ftp/python/3.12.0/python-3.12.0-amd64.exe) |
| MySQL | 8.0 | [Installer 8.0.46](https://dev.mysql.com/downloads/installer/) |
| Node.js | 18+ | [下载页](https://nodejs.org/en/download) · [v20 .msi](https://nodejs.org/dist/v20.20.2/node-v20.20.2-x64.msi) |
| Django | 4.2.23 | [PyPI](https://pypi.org/project/Django/4.2.23/)（pip 自动装） |

检查版本：`python --version`、`node --version`、`npm --version`、`mysql --version`。

什么都没装就按上表装三样
- Anaconda 勾 **Add to PATH**。
- MySQL 端口由 3306 改 **3366**、设 root 密码、勾 Windows 服务（MySQL80）。
- Node 选 `.msi`。
- 其它依赖由 pip/npm 按锁文件自动安装。

### MySQL 命令行配置

- 「MySQL 8.0 Command Line Client」打开即可输入密码连接MySQL。
- 把 `C:\Program Files\MySQL\MySQL Server 8.0\bin` 加进 PATH 变量里，**重开命令行**，`where mysql` 验证。
- 装在别的目录时到 `services.msc` 看 MySQL80 的可执行文件路径。
- 或命令全路径：`"C:\Program Files\MySQL\MySQL Server 8.0\bin\mysql.exe" -uroot -p -h127.0.0.1 -P3366 -e "SELECT VERSION();"`

## 2. 端口

| 服务 | 地址 |
|---|---|
| 前端 | `http://127.0.0.1:41770` |
| 后端 | `127.0.0.1:41771` |
| MySQL | `127.0.0.1:3366` |

前端是唯一入口，`/api` `/media` `/static` 由 Vite 代理到 41771。  
端口固定；要改需同步 `vite.config.js`、`package.json` scripts、启动脚本、`settings.py` 的 CORS 配置。

## 3. 部署（按顺序）

```bash
git clone https://github.com/stitch-top/projects-hub.git

# backend/ 后端，frontend/ 前端，根目录放启停脚本
cd projects-hub/ledger-platform
```

**① 建库**：先 `sc query MySQL80` 确认 RUNNING，否则 `net start MySQL80`。

```bash
mysql -uroot -p -h127.0.0.1 -P3366
```
```sql
CREATE DATABASE IF NOT EXISTS ledger_platform DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

在 `mysql>` 下执行上面一条语句即可；退出直接关窗口。  
用「MySQL 8.0 Command Line Client」时，输完密码后同样粘这一条。

**② 环境变量**
- `cd backend` → `copy .env.example .env` → `.env`填 `DB_PASSWORD`（root 密码）。
- 其余默认 `DB_NAME=ledger_platform`、`DB_USER=root`、`DB_HOST=127.0.0.1`、`DB_PORT=3366`。
- 可选 `DJANGO_SECRET_KEY`、`DJANGO_DEBUG`、`DJANGO_ALLOWED_HOSTS`。`.env` 不入库。

**③ 后端**

```bash
cd backend
pip install -r requirements.txt
python manage.py migrate

# 默认 admin / admin@2026.com，登录后尽快改
python manage.py init_superuser
python manage.py init_catalog
python manage.py init_menus
python manage.py runserver 127.0.0.1:41771
```

**④ 前端**（另开一个窗口）

```bash
cd frontend
npm install
npm run dev
```

浏览器打开 **http://127.0.0.1:41770**，用 `admin` / `admin@2026.com` 登录。

**⑤ 日常启停**：双击 `start-platform.bat` / `stop-platform.bat`。  
脚本按自身目录定位，`resolve-paths.ps1` 会从当前 PATH + 注册表持久 PATH 自动找 `python` / `npm.cmd`（任意盘符、不受双击旧 PATH 影响）。  
仍找不到：复制 `local-env.bat.example` 为 `local-env.bat`，填 `PYTHON_EXE` / `NPM_CMD` 绝对路径（或设同名环境变量）。  
MySQL 服务自行保持运行。

## 4. 验证

`python manage.py check` 无报错 → 41771 的 `/api/auth/login/` 返回 405 → 41770 出现登录页 → 登录看到两级菜单 → 「账单分类」有内置分类与渠道。

## 5. 账号与权限

| 角色 | 权限 |
|---|---|
| 账单操作员 `editor` | 自己的账单、分类渠道、统计 |
| 平台管理员 `admin` | 全部 + 人员账号、授权、菜单 |

注册默认 `editor`。管理员建号不发密码，给一次性激活码；首次登录强制设密码。  
账单按 `owner` 隔离，管理员默认看全部。  
菜单存在数据库，按角色勾「可查看/可新增/可编辑/可删除」，管理员权限恒定全开。

## 6. 功能

账单管理与筛选导出、分类与渠道维护、查询统计（含金额 TOP10）、周/月/年汇总、消费分析、人员与账号、角色授权、菜单设计、我的资料。

## 7. 常见问题

| 现象 | 处理 |
|---|---|
| `Access denied for user 'root'` | 核对 `.env` 的 `DB_PASSWORD` |
| `Can't connect to MySQL server` | `net start MySQL80`；核对端口 |
| `mysql` 命令找不到 / 改 PATH 无效 | 配 PATH 后重开命令行（第 1 节） |
| Command Line Client 不能带 `-e` | 用普通 cmd 或全路径调用 |
| `Unknown database 'ledger_platform'` | 执行第 3 节 ① |
| 登录报 401 | 后端 41771 未启动 |
| 分类/渠道为空 | `python manage.py init_catalog` |
| 菜单缺项 | 「菜单设计」勾选「可查看」 |
| 忘记管理员密码 | `init_superuser --password 新密码` |

## 8. 安全

当前为本机开发配置（`DEBUG=1`、默认 `SECRET_KEY`、`runserver`）。  
公网部署需以下配置
- `DJANGO_DEBUG=0`、随机 `DJANGO_SECRET_KEY`、正确 `DJANGO_ALLOWED_HOSTS`。
- gunicorn + Nginx + HTTPS + `collectstatic`、更换数据库密码、首次登录即改管理员密码。

## 9. 可选：用 Docker 只起数据库

```bash
docker compose --env-file backend/.env -f docker-compose.db.yml up -d
docker compose -f docker-compose.db.yml down
```

用此方案可跳过 ① 建库；与本机 3366 端口互斥，不要同时运行。
