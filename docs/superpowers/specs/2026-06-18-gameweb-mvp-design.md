# GameWeb MVP 设计与实施方案

## 1. 项目定位

GameWeb 是一个面向课程/项目验收的 AI 互动游戏生成与发布平台。用户可以注册登录，在首页浏览已发布的互动小游戏，进入详情页或直接游玩；也可以在 Create 页面输入游戏创意，由后端生成任务驱动 Agent 产出可运行的 Web 游戏文件，并发布到平台首页。

MVP 的目标不是实现完全通用的任意游戏生成器，而是实现一条稳定、可演示、可验收的完整闭环：

1. 用户完成注册、登录、退出登录。
2. 首页展示至少 3 个已发布互动游戏。
3. 用户可以搜索、按标签筛选、查看详情、点赞、收藏、游玩。
4. Play 页面从对象存储地址加载游戏产物并运行。
5. Create 页面接收文字创意和上传素材，创建生成任务。
6. Agent 生成游戏产物、保存元数据、发布到 Home。
7. 项目提供启动命令、测试数据、环境变量、设计文档和验收说明。

## 2. MVP 范围

### 2.1 必须实现

- 邮箱注册、邮箱登录、退出登录。
- Session 或 JWT 登录态校验。
- 首页游戏列表，展示封面、标题、作者、简介、标签、发布时间、游玩次数。
- 游戏搜索、标签筛选、详情页、点赞、收藏。
- Play 页面加载远端产物 URL 中的游戏文件，并在 iframe 中运行。
- Create 页面支持文本创意输入、图片/文件上传入口、生成任务提交。
- 生成任务状态流转：pending、running、succeeded、failed。
- Agent 生成至少 3 类模板游戏，例如点击计分类、躲避类、问答类。
- 发布后自动写入数据库，Home 可看到新游戏。
- 本地对象存储模拟目录，保存每个游戏的 `index.html`、`metadata.json`、封面文件。
- Docker Compose 或清晰启动命令。
- `.env.example` 和测试数据初始化脚本。

### 2.2 加分项

- Google/GitHub OAuth 第三方登录接入设计与回调页面。
- 游戏详情页展示点赞数、收藏数、游玩次数。
- Agent 执行日志、失败重试、版本管理、Remix 派生。
- 资源配额、内容审核、安全沙箱。
- 生成成本统计。

### 2.3 暂不实现

- 真正支持任意复杂游戏自动生成。
- 在线多人游戏。
- 真实云对象存储强依赖。
- 支付、订阅、团队协作。
- 生产级 CDN、灰度发布和复杂监控系统。

## 3. 技术栈

### 3.1 前端

- React + Vite + TypeScript。
- React Router 管理 Home、Detail、Play、Create、Login、Register。
- TanStack Query 或简单 fetch hooks 管理 API 请求。
- CSS Modules 或 Tailwind CSS 实现页面样式。
- iframe 沙箱运行游戏产物。

### 3.2 后端

- FastAPI 提供 REST API。
- SQLAlchemy 管理数据模型。
- SQLite 作为 MVP 数据库。
- Pydantic 定义请求和响应结构。
- Uvicorn 运行服务。

### 3.3 存储

- 数据库保存用户、游戏、标签、任务、点赞、收藏等结构化数据。
- 本地 `storage/games/{game_id}/` 模拟对象存储。
- 后端通过静态文件服务暴露 `/assets/games/{game_id}/index.html`。
- 后续可替换为 S3、MinIO、Cloudflare R2 或阿里云 OSS。

### 3.4 Agent 与生成

- MVP 使用模板化生成器，输入创意后选择合适模板。
- 模板变量包括标题、主题、标签、玩法说明、难度参数、颜色和文案。
- 保留 LLM Provider 接口，后续可以接 OpenAI、Claude、本地模型等。
- 生成结果必须写入文件系统并落库，保证 Play 页面加载的是产物地址，而不是前端硬编码组件。

### 3.5 部署

- 本地开发：前端 Vite、后端 Uvicorn。
- 一键演示：Docker Compose 启动 frontend、backend，并挂载 SQLite 与 storage。
- 交付时提供线上 Demo 地址；如果只能本地运行，则提供完整本地启动方式。

## 4. 系统架构

```text
Browser
  |
  |-- React Frontend
  |     |-- Auth pages
  |     |-- Home / Detail / Play / Create
  |
  |-- FastAPI Backend
        |-- Auth Service
        |-- Game Service
        |-- Create Task Service
        |-- Agent Orchestrator
        |-- Static Asset Service
  |
  |-- SQLite Database
  |
  |-- Local Object Storage
        |-- storage/games/{game_id}/index.html
        |-- storage/games/{game_id}/metadata.json
        |-- storage/games/{game_id}/cover.png
```

系统按职责分为四层：

- 表现层：React 页面负责交互、状态展示和 iframe 游戏运行。
- API 层：FastAPI 负责鉴权、业务接口、文件上传和静态资源暴露。
- 业务层：认证、游戏、任务、生成、发布分别封装为服务。
- 数据层：SQLite 保存业务数据，本地目录保存游戏产物。

## 5. 核心模块设计

### 5.1 登录注册模块

功能：

- 邮箱注册。
- 邮箱密码登录。
- 退出登录。
- 获取当前登录用户。
- 保护 Create、点赞、收藏等需要登录的接口。

MVP 实现：

- 密码使用 bcrypt 哈希保存。
- 登录后签发 JWT，前端存储在 httpOnly cookie 或 localStorage。
- 推荐课程交付版使用 cookie + FastAPI dependency 校验。

可选加分：

- Google/GitHub OAuth。
- OAuth 登录成功后绑定或创建用户。
- 回调页展示第三方授权和账号绑定结果。

验收方式：

- 注册一个新账号。
- 登录后访问 `/api/auth/me` 返回用户信息。
- 退出后访问受保护接口返回 401。

### 5.2 Home 模块

功能：

- 展示平台内所有已发布互动游戏。
- 游戏卡片包含封面、标题、作者、简介、标签、发布时间、游玩次数。
- 支持搜索标题/简介。
- 支持标签筛选。
- 支持进入详情页和直接 Play。

MVP 数据要求：

- 初始化至少 3 个示例游戏。
- 至少 1 个示例游戏来自 Create 流程生成并发布。

验收方式：

- 页面可看到至少 3 个游戏。
- 搜索关键词后列表变化。
- 点击标签后只展示匹配游戏。
- 点击 Play 可以进入运行页面。

### 5.3 游戏详情模块

功能：

- 展示游戏标题、封面、作者、简介、玩法说明、标签、发布时间。
- 展示点赞数、收藏数、游玩次数。
- 登录用户可以点赞和收藏。
- 提供 Play 按钮。

MVP 实现：

- 点赞和收藏使用唯一约束避免重复。
- 游玩次数在进入 Play 页面时自增。

验收方式：

- 点赞后数量增加，再次点击取消。
- 收藏后用户收藏状态可见。
- Play 后游玩次数增加。

### 5.4 Play 模块

功能：

- 点击互动游戏后，根据数据库中的产物地址加载游戏。
- 游戏在 Web 中运行。
- 页面展示返回首页、查看详情、当前游戏标题等基础控制。

关键要求：

- 不能只加载前端硬编码组件。
- 必须能证明游戏来自 `bundle/manifest/asset` 指向的产物地址。

MVP 实现：

- 每个游戏产物目录包含：
  - `index.html`
  - `metadata.json`
  - `cover.png`
- 数据库中 `games.play_url` 指向 `/assets/games/{game_id}/index.html`。
- 前端 Play 页面使用 iframe 加载 `play_url`。
- iframe 设置 sandbox，允许脚本运行，但限制顶层跳转和外部权限。

验收方式：

- 查看数据库或 API 响应可看到 `play_url`。
- Play 页面 iframe 的 src 来自后端返回。
- 生成后的游戏可以直接运行。

### 5.5 Create 模块

功能：

- 输入文字创意。
- 可上传图片/文件/视频素材入口。
- 提交后创建生成任务。
- 展示任务进度、执行日志、生成结果。
- 成功后显示产物地址、数据库记录和可游玩入口。

MVP 表单字段：

- `prompt`：游戏创意，必填。
- `title`：游戏标题，可选，未填时自动生成。
- `tags`：标签，可选。
- `difficulty`：难度，可选。
- `assets`：上传素材，可选。

任务状态：

- `pending`：已创建。
- `running`：Agent 正在生成。
- `succeeded`：生成并发布成功。
- `failed`：生成失败。

验收方式：

- 输入一个新创意后触发任务。
- 页面显示进度和日志。
- 成功后展示游戏地址。
- 回到 Home 可以看到新游戏。
- 点击 Play 可以运行生成游戏。

### 5.6 Agent 生成模块

职责：

- 接收 Create 任务。
- 解析用户创意。
- 选择模板。
- 生成游戏文件。
- 保存产物。
- 写入游戏元数据。
- 更新任务状态。

MVP 模板：

1. 点击计分类：玩家点击目标得分，限时挑战。
2. 躲避类：玩家移动角色躲避障碍物，坚持越久分数越高。
3. 问答类：根据主题生成简单选择题或知识问答。

生成流程：

```text
Create request
  -> create generation_task
  -> Agent starts
  -> analyze prompt
  -> select template
  -> render index.html
  -> write metadata.json
  -> create cover placeholder
  -> save files to storage
  -> insert game row
  -> mark task succeeded
```

失败处理：

- 任一步失败则记录错误日志。
- 任务状态更新为 `failed`。
- 前端展示失败原因和重试按钮。

后续增强：

- 引入 LLM 生成更丰富的代码和文案。
- 增加自动运行测试。
- 增加 Agent 自修复和版本管理。
- 增加内容安全审核。

## 6. 数据模型

### 6.1 users

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 用户 ID |
| email | string | 邮箱，唯一 |
| password_hash | string | 密码哈希 |
| display_name | string | 昵称 |
| avatar_url | string | 头像 |
| provider | string | local/google/github |
| created_at | datetime | 创建时间 |

### 6.2 games

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 游戏 ID |
| title | string | 标题 |
| slug | string | URL 标识 |
| description | text | 简介 |
| author_id | string | 作者用户 ID |
| cover_url | string | 封面地址 |
| play_url | string | 游戏运行地址 |
| manifest_url | string | 元数据地址 |
| status | string | draft/published/archived |
| source_task_id | string | 来源生成任务 |
| play_count | integer | 游玩次数 |
| created_at | datetime | 创建时间 |
| published_at | datetime | 发布时间 |

### 6.3 tags

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 标签 ID |
| name | string | 标签名 |

### 6.4 game_tags

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| game_id | string | 游戏 ID |
| tag_id | string | 标签 ID |

### 6.5 generation_tasks

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 任务 ID |
| user_id | string | 创建用户 |
| prompt | text | 用户创意 |
| status | string | pending/running/succeeded/failed |
| progress | integer | 0-100 |
| logs | text/json | 执行日志 |
| result_game_id | string | 生成成功后的游戏 ID |
| error_message | text | 失败原因 |
| created_at | datetime | 创建时间 |
| updated_at | datetime | 更新时间 |

### 6.6 likes

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| user_id | string | 用户 ID |
| game_id | string | 游戏 ID |
| created_at | datetime | 创建时间 |

### 6.7 favorites

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| user_id | string | 用户 ID |
| game_id | string | 游戏 ID |
| created_at | datetime | 创建时间 |

### 6.8 uploaded_assets

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| id | string | 素材 ID |
| user_id | string | 上传用户 |
| task_id | string | 关联任务 |
| file_name | string | 文件名 |
| file_type | string | 文件类型 |
| file_url | string | 存储地址 |
| created_at | datetime | 创建时间 |

## 7. API 设计

### 7.1 Auth

- `POST /api/auth/register`：邮箱注册。
- `POST /api/auth/login`：邮箱登录。
- `POST /api/auth/logout`：退出登录。
- `GET /api/auth/me`：获取当前用户。

### 7.2 Games

- `GET /api/games`：游戏列表，支持 `q`、`tag`、`page`。
- `GET /api/games/{id}`：游戏详情。
- `POST /api/games/{id}/play`：记录一次游玩。
- `POST /api/games/{id}/like`：点赞或取消点赞。
- `POST /api/games/{id}/favorite`：收藏或取消收藏。

### 7.3 Create

- `POST /api/assets/upload`：上传素材。
- `POST /api/generation-tasks`：创建生成任务。
- `GET /api/generation-tasks/{id}`：查看任务状态。
- `POST /api/generation-tasks/{id}/retry`：失败重试。

### 7.4 Static Assets

- `GET /assets/games/{game_id}/index.html`：游戏入口文件。
- `GET /assets/games/{game_id}/metadata.json`：游戏元数据。
- `GET /assets/games/{game_id}/cover.png`：封面。

## 8. 前端页面设计

### 8.1 Login/Register

- 邮箱、密码输入框。
- 登录/注册按钮。
- 表单错误提示。
- 登录成功跳转 Home。

### 8.2 Home

- 顶部导航：Logo、搜索框、Create、登录状态。
- 标签筛选区域。
- 游戏卡片网格。
- 空状态和加载状态。
- 每张卡片提供 Detail 和 Play 入口。

### 8.3 Detail

- 游戏封面、标题、作者、简介。
- 标签、发布时间、游玩次数。
- 点赞、收藏、Play 按钮。

### 8.4 Play

- 顶部返回和标题栏。
- 中间 iframe 运行游戏。
- 右侧或下方展示基础信息。

### 8.5 Create

- 创意输入框。
- 标题、标签、难度。
- 上传素材入口。
- 提交生成按钮。
- 任务进度条。
- Agent 日志。
- 成功结果：产物地址、详情页、Play 按钮。

## 9. 安全设计

- 密码只保存哈希，不保存明文。
- 受保护接口必须校验登录态。
- 上传文件限制大小和类型。
- 游戏产物运行在 iframe sandbox 中。
- Agent 产物只允许写入 `storage/games/{game_id}/`。
- 静态资源服务禁止目录穿越。
- 环境变量通过 `.env.example` 说明，不提交真实密钥。
- OAuth client secret、LLM API key 等只从环境变量读取。

## 10. 测试与验收

### 10.1 测试数据

系统初始化时写入：

- 2 个测试用户。
- 至少 3 个游戏。
- 至少 1 个由 Create 流程生成的游戏。
- 5 个常用标签，例如 Arcade、Puzzle、Quiz、Action、Casual。

### 10.2 后端测试

- 注册登录成功和失败场景。
- 未登录访问受保护接口返回 401。
- 游戏列表、搜索、标签筛选。
- 点赞、收藏唯一性。
- 创建生成任务和状态更新。
- Play 计数自增。

### 10.3 前端验证

- 登录后导航状态变化。
- Home 至少展示 3 个游戏。
- 搜索和标签筛选可用。
- Create 提交后展示任务进度。
- 任务成功后可以 Play。
- Play iframe src 来自 API 返回的 `play_url`。

### 10.4 手工验收步骤

1. 按 README 启动项目。
2. 使用测试账号登录。
3. 在 Home 查看 3 个游戏。
4. 搜索一个关键词并使用标签筛选。
5. 打开详情页，点赞和收藏。
6. 点击 Play，确认游戏可运行。
7. 进入 Create，输入新创意并提交。
8. 查看任务进度和日志。
9. 生成成功后进入 Play。
10. 回到 Home，确认新游戏已发布。

## 11. 启动与部署方案

### 11.1 本地开发启动

推荐命令：

```bash
cp .env.example .env
docker compose up --build
```

或分开启动：

```bash
cd backend
python -m venv .venv
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

```bash
cd frontend
npm install
npm run dev
```

### 11.2 环境变量

`.env.example` 至少包含：

```bash
DATABASE_URL=sqlite:///./data/gameweb.db
JWT_SECRET=change-me
STORAGE_ROOT=./storage
PUBLIC_ASSET_BASE_URL=http://localhost:8000/assets
FRONTEND_ORIGIN=http://localhost:5173
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GITHUB_CLIENT_ID=
GITHUB_CLIENT_SECRET=
LLM_PROVIDER=mock
LLM_API_KEY=
```

### 11.3 线上 Demo

课程交付时可选择：

- 前端部署到 Vercel/Netlify。
- 后端部署到 Render/Railway/Fly.io。
- 数据库继续使用 SQLite 或替换为 PostgreSQL。
- 对象存储继续本地挂载或替换为 S3/R2/OSS。

如果只提供本地 Demo，必须在 README 写清楚完整启动方式和测试账号。

## 12. 实施计划

### 阶段 1：项目脚手架

- 初始化 frontend、backend、docker-compose。
- 配置 `.env.example`。
- 建立数据库连接和基础目录。

交付物：

- 前后端可以启动。
- 健康检查接口可访问。

### 阶段 2：认证模块

- 用户模型、注册、登录、退出、当前用户接口。
- 前端 Login/Register 页面。
- 登录态导航展示。

交付物：

- 可以注册登录。
- 未登录不能访问 Create。

### 阶段 3：游戏浏览模块

- games、tags、likes、favorites 数据模型。
- 初始化测试数据。
- Home、Detail、搜索、标签筛选。
- 点赞、收藏、游玩次数。

交付物：

- Home 至少展示 3 个游戏。
- 搜索、筛选、详情、Play 入口可用。

### 阶段 4：Play 与对象存储

- 实现 `storage/games/{game_id}` 目录结构。
- 后端暴露静态资源。
- Play 页面 iframe 加载 `play_url`。
- 初始化示例游戏产物。

交付物：

- Play 页面能运行来自产物地址的游戏。
- 可通过 API 证明产物地址来自数据库。

### 阶段 5：Create 与 Agent

- generation_tasks 数据模型。
- Create 表单和任务进度展示。
- 模板化 Agent 生成器。
- 生成成功后发布游戏。
- 失败日志和重试接口。

交付物：

- 输入创意可以生成并发布新游戏。
- Home 和 Play 可访问生成结果。

### 阶段 6：文档与验收

- README。
- 系统设计文档。
- 测试数据说明。
- 完成度说明。
- 测试与验证证据。
- AI 协作记录。

交付物：

- 交付项全部满足截图要求。
- 可以按手工验收步骤完整演示。

## 13. 交付清单

| 提交项 | 是否必选 | MVP 交付内容 |
| --- | --- | --- |
| 源码仓库 | 必选 | GitHub 链接，包含清晰 commit 记录，建议不少于 3 次提交 |
| Demo 地址 | 必选 | 线上地址或完整本地启动方式 |
| 启动命令 | 必选 | Docker Compose 优先，另提供前后端分开启动命令 |
| 测试数据 | 必选 | 初始化 3 个游戏，至少 1 个来自 Create 流程 |
| 环境变量 | 必选 | `.env.example`，不提交真实密钥 |
| 系统设计文档 | 必选 | 本文档及 README 中的架构、接口、数据模型、Agent 流程 |
| 技术栈 | 必选 | React、FastAPI、SQLite、本地对象存储、模板 Agent |
| 完成度说明 | 必选 | 标明已完成、未完成、Mock 内容和后续计划 |
| 测试与验证证据 | 可选 | 测试日志、截图路径、手工验收记录 |
| 演示视频 | 可选 | 5 分钟内，覆盖登录、Create、发布、Home、Play |
| AI 协作记录 | 可选 | 使用的 AI 工具、prompt、贡献比例、review 和测试方法 |

## 14. 完成度说明模板

已完成：

- 邮箱注册、登录、退出。
- Home 游戏列表、搜索、标签筛选。
- 游戏详情、点赞、收藏、游玩次数。
- Play 页面从对象存储地址加载游戏。
- Create 创建任务、Agent 生成、发布到 Home。
- 测试数据、环境变量示例、启动命令、设计文档。

Mock 或简化：

- Google/GitHub 第三方登录只完成接口设计或配置预留。
- Agent 使用模板化生成，未实现完全自由的复杂游戏生成。
- 对象存储使用本地目录模拟。
- 内容审核和资源配额为基础校验。

后续迭代：

- 接入真实 LLM 生成游戏代码。
- 增加 Agent 自动测试与失败自修复。
- 接入真实云对象存储。
- 支持 Remix、版本管理、生成成本统计。

## 15. 风险与应对

| 风险 | 影响 | 应对 |
| --- | --- | --- |
| LLM 生成结果不稳定 | Create 不能稳定验收 | MVP 使用模板化生成，LLM 作为增强 |
| Play 只像本地组件 | 不满足验收要求 | 强制通过 `play_url` iframe 加载产物 |
| 时间不足 | 影响完整度 | 优先完成登录、Home、Play、Create 闭环 |
| 第三方 OAuth 配置复杂 | 阻塞登录验收 | 邮箱登录必做，OAuth 作为加分预留 |
| 上传文件安全 | 运行风险 | 限制类型、大小、路径，产物沙箱运行 |
| 部署环境不稳定 | Demo 不可访问 | 提供 Docker Compose 本地启动兜底 |

## 16. MVP 验收标准

项目达到 MVP 完成标准需要同时满足：

1. 可以使用邮箱账号注册、登录、退出。
2. Home 页面至少展示 3 个互动游戏。
3. 至少 1 个游戏由 Create 流程生成并发布。
4. Play 页面加载的游戏来自后端返回的产物 URL。
5. Create 可以输入创意并看到任务状态和生成结果。
6. 数据库中有游戏、用户、任务、标签等核心记录。
7. 有 `.env.example`、启动命令、测试数据、设计文档和完成度说明。
8. 按手工验收步骤可以完整演示主要流程。
