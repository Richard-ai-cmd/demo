# GameWeb MVP 系统设计文档

最后更新：2026-06-20

## 1. 文档目标

本文档描述 GameWeb MVP 的系统设计，用于项目评审、后续维护和部署交接。覆盖范围包括：

- 系统架构与部署拓扑
- 核心 REST API
- 数据模型与对象存储模型
- HTML5 多 Agent 生成流程
- 上传素材与远程游戏资源协议
- 安全方案
- 当前已知问题与后续演进建议

GameWeb 当前定位是“可浏览、可生成、可发布、可运行 HTML5 小游戏”的 MVP。系统不依赖 Unity，生成产物是可被浏览器 iframe 加载的 `index.html` 游戏包。

## 2. 设计目标与边界

### 2.1 设计目标

- 用户可以注册、登录、退出，并访问受保护的 Create 页面。
- Home 展示已发布游戏，支持搜索、标签筛选、详情、点赞、收藏和 Play。
- Create 支持输入标题、提示词、标签、上传素材，创建生成任务。
- 生成任务执行后保存为草稿游戏，用户可手动发布、取消发布或删除。
- Play 页面不内置游戏逻辑，而是加载后端返回的 `play_url`。
- 游戏产物支持本地文件模拟存储，也支持 MinIO 模拟真实对象存储。
- Agent 流程能生成简单 HTML5 游戏，并记录可追踪的 Agent 执行日志。

### 2.2 非目标

- 不实现 Unity 工程生成。
- 不做生产级多人协作、计费、审核流和推荐算法。
- 不保证真实 LLM 生成质量达到商业游戏水准。
- 当前 QA Agent 只做静态检查，不实际启动浏览器运行游戏。
- 当前数据库使用 SQLite，适合 MVP 和本地演示，不作为高并发生产数据库设计。

### 2.3 交付条件覆盖矩阵

| 设计项 | 本文档说明位置 | 覆盖内容 |
| --- | --- | --- |
| 总体架构 | 第 3、4、5 节 | 前端、后端、异步任务、Agent Orchestrator、数据库、对象存储、运行时隔离和协作关系 |
| 数据模型 | 第 7 节 | 用户、游戏、版本、素材、生成任务、Agent 日志、发布状态的建模方式 |
| Agent 编排 | 第 9 节 | 是否使用 OpenClaw、Hermes、Pi Agent、LangGraph、自研状态机，以及拆分理由 |
| 远端产物协议 | 第 8 节 | 生成游戏以 bundle/manifest 形式交付给 Play 的文件结构与 URL 流转 |
| 安全隔离 | 第 11 节 | 上传素材、Prompt Injection、任意生成代码执行、密钥保护和资源限制 |
| 失败恢复 | 第 13 节 | 模型输出不稳定、构建失败、上传失败、发布失败、加载失败的恢复策略 |
| 可观测性 | 第 14 节 | 生成过程、Agent 输入输出、用户操作、错误日志和演示证据记录方式 |

## 3. 总体架构

```mermaid
flowchart LR
  U[User Browser] --> FE[React + Vite Frontend]
  FE -->|REST JSON / Multipart| API[FastAPI Backend]
  FE -->|iframe src = play_url| OBJ[(Object Storage Public URL)]

  API --> DB[(SQLite Database)]
  API --> STORE[ObjectStorage Adapter]
  STORE --> LOCAL[(Local storage_root)]
  STORE --> MINIO[(MinIO bucket)]

  API --> GEN[Generation Service]
  GEN --> ORCH[HTML5 Orchestrator]
  ORCH --> DESIGN[Design Agent]
  ORCH --> PROG[Programming Agent]
  ORCH --> QA[QA Agent]
  PROG -->|optional| LLM[OpenAI-compatible LLM / DeepSeek]

  GEN --> STORE
  STORE --> OBJ
```

### 3.1 前端

- 技术栈：React、TypeScript、Vite。
- 入口页面：
  - Home：已发布游戏列表、搜索、标签、收藏状态。
  - Detail：游戏详情、点赞、收藏、Play 入口。
  - Play：通过 iframe 加载 `game.play_url`。
  - Create：素材上传、任务创建、任务进度、已生成游戏发布控制、任务历史。
  - Saved：收藏列表。
- API 基址通过 `VITE_API_BASE_URL` 配置，默认 `http://localhost:8000`。
- 登录态当前保存在 `localStorage.access_token`，请求时放入 `Authorization: Bearer <token>`。

### 3.2 后端

- 技术栈：FastAPI、SQLAlchemy、Pydantic、python-jose、passlib/bcrypt。
- 配置文件：后端默认读取 `backend/.env`；也可通过 `GAMEWEB_ENV_FILE` 指定其他 dotenv 文件。
- API 模块：
  - `auth.py`：注册、登录、退出、当前用户。
  - `games.py`：游戏列表、详情、播放计数、点赞、收藏、发布、删除。
  - `generation.py`：生成任务创建、查询、删除、重试。
  - `assets.py`：上传素材。
- 生成任务通过 `ThreadPoolExecutor(max_workers=2)` 异步执行。

### 3.3 数据层

- 关系型元数据保存在 SQLite：
  - 用户、游戏、标签、生成任务、点赞、收藏、上传素材。
- 游戏可运行产物保存在对象存储：
  - `games/{task_id}/index.html`
  - `games/{task_id}/metadata.json`
  - `games/{task_id}/cover.svg`
  - `games/{task_id}/assets/*`
- 对象存储支持：
  - `local`：写入 `STORAGE_ROOT/{bucket}/{key}`，通过后端 `/assets` 静态路由访问。
  - `minio`：写入 MinIO bucket，通过 `OBJECT_STORAGE_PUBLIC_BASE_URL` 暴露给浏览器。

### 3.4 架构候选与选择理由

| 候选方案 | 组成 | 优点 | 缺点 | 结论 |
| --- | --- | --- | --- | --- |
| 纯前端静态 Demo | React 内置游戏和假数据 | 实现最快 | 无真实存储、无真实 Play URL、无法验证生成链路 | 不满足交付条件 |
| 前后端 + SQLite + local storage | React + FastAPI + SQLite + 本地文件 | 简单稳定，适合单机演示 | 对象存储语义不完整，迁移到真实存储需要额外验证 | 保留为测试和非 Docker 模式 |
| 前后端 + SQLite + MinIO + 自研 Agent 状态机 | React + FastAPI + SQLite + MinIO + HTML5 Agents | 能覆盖真实对象存储、任务历史、发布流和 Play 远程加载；复杂度适合 MVP | 非生产级队列和数据库，运行时 QA 不完整 | 当前采用 |
| 微服务 + PostgreSQL + 队列 + LangGraph | 独立 auth/game/generation 服务 + worker + 编排框架 | 生产扩展性更好 | 对 MVP 过重，增加部署和调试成本 | 后续演进方向 |

当前采用“单体后端 + 进程内异步任务 + MinIO 对象存储模拟”的原因：

- 交付重点是证明从 prompt 到可运行远程游戏包的闭环，而不是证明分布式系统能力。
- 单体 FastAPI 能让 API、数据库事务、任务状态和对象存储写入保持在一个代码边界内，便于调试和验收。
- MinIO 提供接近真实对象存储的 bucket/key/public URL 模型，能验证 Play iframe 从远端资源加载游戏。
- 自研轻量 Orchestrator 足以表达 Design、Programming、QA、Storage 的职责边界，避免为简单 HTML5 游戏引入过重依赖。

### 3.5 运行时隔离与协作边界

运行时分为四个隔离层：

| 层 | 运行内容 | 边界 | 失败影响 |
| --- | --- | --- | --- |
| Browser UI | React 页面、用户操作、iframe 容器 | 只通过 REST API 和 `play_url` 与后端/对象存储交互 | 前端错误不会破坏数据库，但会影响操作体验 |
| Backend API | 鉴权、业务规则、任务调度、DB 写入 | 统一校验用户身份和资源所有权 | API 异常返回错误码，任务可标记 failed |
| Generation Runtime | Agent 编排、LLM 调用、静态 QA、bundle 生成 | 在线程池中执行，结果写回 `generation_tasks` | 单任务失败不应影响其他任务 |
| Game Runtime | 生成的 `index.html` 在 iframe 中运行 | 与主应用 UI 分离，通过对象存储 URL 加载 | 游戏 JS 错误只影响当前 iframe |

当前 MVP 的隔离是“应用级隔离”，不是强沙箱隔离。生产环境如果允许不可信用户生成复杂 JS，需要进一步使用独立域名、严格 CSP、私有对象访问、运行时 QA 和内容审核。

## 4. 运行与部署拓扑

### 4.1 Docker Compose 拓扑

```mermaid
flowchart TB
  subgraph Host[Local Host]
    FEPORT[localhost:5173]
    APIPORT[localhost:8000]
    MINIOPORT[localhost:9000]
    CONSOLE[localhost:9001]
    DATA[data/gameweb.db]
    MINIODATA[minio-data/]
  end

  FEPORT --> FRONTEND[frontend container]
  APIPORT --> BACKEND[backend container]
  MINIOPORT --> MINIO[minio container]
  CONSOLE --> MINIO

  BACKEND --> DATA
  BACKEND -->|http://minio:9000| MINIO
  MINIO --> MINIODATA
  INIT[minio-init container] -->|create bucket + anonymous download| MINIO
  FRONTEND -->|VITE_API_BASE_URL=http://localhost:8000| BACKEND
```

Docker Compose 中后端会强制使用 MinIO：

- `OBJECT_STORAGE_PROVIDER=minio`
- 容器内 endpoint：`http://minio:9000`
- 浏览器公开 URL：`http://localhost:9000/gameweb`
- bucket：`gameweb`
- `minio-init` 创建 bucket 并开启匿名下载，保证 iframe 能加载游戏产物。

### 4.2 本地非 Docker 拓扑

非 Docker 模式下可以使用 `OBJECT_STORAGE_PROVIDER=local`：

- 后端写入 `./storage/gameweb/...`
- 后端挂载 `/assets`
- 浏览器访问 `http://localhost:8000/assets/gameweb/games/{task_id}/index.html`

如果本地非 Docker 也要使用 MinIO，需要确保：

- MinIO 服务正在监听 `localhost:9000`
- `OBJECT_STORAGE_ENDPOINT_URL=http://localhost:9000`
- `OBJECT_STORAGE_PUBLIC_BASE_URL=http://localhost:9000/gameweb`
- bucket 已创建并允许匿名下载对象

## 5. 核心业务流程

### 5.1 登录与鉴权流程

```mermaid
sequenceDiagram
  participant B as Browser
  participant API as FastAPI
  participant DB as SQLite

  B->>API: POST /api/auth/login
  API->>DB: query users by email
  DB-->>API: user + password_hash
  API->>API: bcrypt verify + JWT sign
  API-->>B: access_token
  B->>B: localStorage.setItem(access_token)
  B->>API: Authorization: Bearer token
  API->>API: jwt.decode + exp validation
  API->>DB: load user by sub
  API-->>B: protected resource
```

### 5.2 游戏生成与发布流程

```mermaid
sequenceDiagram
  participant B as Create Page
  participant API as Generation API
  participant DB as SQLite
  participant GEN as Generation Service
  participant AG as Agents
  participant OS as ObjectStorage

  B->>API: POST /api/generation-tasks
  API->>DB: create GenerationTask(status=running, progress=10)
  API-->>B: task response
  API->>GEN: enqueue_generation_task(task_id)

  GEN->>DB: load task, user, uploaded assets
  GEN->>OS: read uploaded asset bytes
  GEN->>AG: build_game_bundle(title, prompt, tags, assets)
  AG-->>GEN: index.html + cover.svg + manifest
  GEN->>OS: publish games/{task_id}/*
  OS-->>GEN: play_url, manifest_url, cover_url
  GEN->>DB: create Game(status=draft)
  GEN->>DB: update task(status=succeeded, result_game_id)

  B->>API: GET /api/generation-tasks/{id}
  API-->>B: progress, logs, result_game_id, publication_status=draft
  B->>API: POST /api/games/{game_id}/publish
  API->>DB: set status=published, published_at=now
```

### 5.3 Play 加载流程

```mermaid
sequenceDiagram
  participant B as Browser
  participant API as FastAPI
  participant DB as SQLite
  participant OBJ as MinIO/local public URL

  B->>API: GET /api/games/{game_id}
  API->>DB: load game if published or owner
  API-->>B: GameDetail(play_url, manifest_url)
  B->>API: POST /api/games/{game_id}/play
  API->>DB: play_count + 1
  B->>OBJ: iframe GET play_url
  OBJ-->>B: games/{task_id}/index.html
  B->>OBJ: optional relative assets
  OBJ-->>B: bundled asset files
```

## 6. 核心 API

### 6.1 Auth API

| Method | Path | Auth | 说明 |
| --- | --- | --- | --- |
| POST | `/api/auth/register` | 否 | 创建本地账号，返回用户信息 |
| POST | `/api/auth/login` | 否 | 校验邮箱密码，返回 Bearer token |
| POST | `/api/auth/logout` | 否 | 删除 cookie 形式 token；当前前端主要清理 localStorage |
| GET | `/api/auth/me` | 是 | 返回当前用户 |

关键设计：

- 密码使用 bcrypt 哈希存储。
- JWT payload 包含 `sub=user.id` 和 `exp`。
- 受保护接口统一通过 `get_current_user` 解析 Bearer token。

### 6.2 Game API

| Method | Path | Auth | 说明 |
| --- | --- | --- | --- |
| GET | `/api/games` | 可选 | 已发布游戏列表，支持 `q` 和 `tag` |
| GET | `/api/games/tags` | 否 | 返回已发布游戏的标签集合 |
| GET | `/api/games/mine` | 是 | 返回当前用户创建的全部游戏，包含 draft 和 published |
| GET | `/api/games/favorites` | 是 | 返回当前用户收藏的已发布游戏 |
| GET | `/api/games/{game_id}` | 可选 | 游戏详情；草稿仅作者可见 |
| POST | `/api/games/{game_id}/play` | 否 | 已发布游戏播放次数 +1 |
| POST | `/api/games/{game_id}/like` | 是 | 点赞/取消点赞 |
| POST | `/api/games/{game_id}/favorite` | 是 | 收藏/取消收藏 |
| POST | `/api/games/{game_id}/publish` | 是 | 作者发布草稿，可上传封面 |
| POST | `/api/games/{game_id}/unpublish` | 是 | 作者取消发布，变为 draft |
| DELETE | `/api/games/{game_id}` | 是 | 作者删除游戏，并清理关联对象 |

关键设计：

- Home 只展示 `status=published` 的游戏。
- `mine` 用于 Create 页面发布控制，展示当前用户全部生成游戏。
- `get_game_detail` 通过 `can_view_game` 控制草稿可见性。
- 删除游戏会删除 likes、favorites、game_tags，并尽量清理生成产物对象。

### 6.3 Generation API

| Method | Path | Auth | 说明 |
| --- | --- | --- | --- |
| POST | `/api/generation-tasks` | 是 | 创建生成任务并入队 |
| GET | `/api/generation-tasks` | 是 | 当前用户任务历史 |
| GET | `/api/generation-tasks/{task_id}` | 是 | 查询单个任务状态、日志、manifest |
| DELETE | `/api/generation-tasks/{task_id}` | 是 | 删除任务历史，并删除关联生成游戏和对象产物 |
| POST | `/api/generation-tasks/{task_id}/retry` | 是 | 使用原始 prompt、title、tags、asset_ids 创建新任务 |

任务状态：

| status | 含义 |
| --- | --- |
| `running` | 任务已创建并正在执行 |
| `succeeded` | 产物已保存，草稿游戏已创建 |
| `failed` | 生成失败，`error_message` 记录原因 |
| `pending` | schema 预留状态，当前创建后直接进入 running |

进度展示当前按阶段映射：

| progress 范围 | status_message |
| --- | --- |
| `<20` | `Task queued` |
| `<45` | `Preparing assets` |
| `<75` | `Generating bundle` |
| `<95` | `Saving draft` |
| `>=95` | `Finalizing` 或最终状态 |

### 6.4 Asset API

| Method | Path | Auth | 说明 |
| --- | --- | --- | --- |
| POST | `/api/assets/upload` | 是 | 上传生成素材，返回 asset id 与公开 URL |

关键设计：

- 只接受 `ALLOWED_ASSET_CONTENT_TYPES` 中的 MIME 类型。
- 单文件大小限制为 `MAX_ASSET_UPLOAD_BYTES`。
- 对象 key 为 `uploads/{user_id}/{safe_name}`。
- 创建生成任务时传入 `asset_ids`，后端会按所有权校验并注入到游戏包。

## 7. 数据模型

### 7.1 ER 图

```mermaid
erDiagram
  users ||--o{ games : authors
  users ||--o{ generation_tasks : owns
  users ||--o{ likes : creates
  users ||--o{ favorites : creates
  users ||--o{ uploaded_assets : uploads

  games ||--o{ likes : receives
  games ||--o{ favorites : receives
  games ||--o{ game_tags : has
  tags ||--o{ game_tags : joins

  generation_tasks ||--o{ uploaded_assets : attaches
```

### 7.2 表结构说明

| 表 | 关键字段 | 说明 |
| --- | --- | --- |
| `users` | `id`, `email`, `password_hash`, `display_name`, `provider`, `created_at` | 用户账号。`email` 唯一 |
| `games` | `id`, `title`, `slug`, `description`, `author_id`, `cover_url`, `play_url`, `manifest_url`, `status`, `source_task_id`, `play_count`, `published_at` | 游戏元数据。`status` 为 `draft` 或 `published` |
| `tags` | `id`, `name` | 标签字典。`name` 唯一 |
| `game_tags` | `game_id`, `tag_id` | 游戏和标签多对多关系 |
| `generation_tasks` | `id`, `user_id`, `prompt`, `title`, `input_tags`, `input_asset_ids`, `status`, `progress`, `logs`, `artifact_manifest`, `result_game_id`, `error_message` | 生成任务和生成过程记录 |
| `likes` | `id`, `user_id`, `game_id`, `created_at` | 点赞记录，`user_id + game_id` 唯一 |
| `favorites` | `id`, `user_id`, `game_id`, `created_at` | 收藏记录，`user_id + game_id` 唯一 |
| `uploaded_assets` | `id`, `user_id`, `task_id`, `file_name`, `file_type`, `file_url`, `storage_path` | 用户上传素材记录 |

### 7.3 版本、日志与发布状态建模

当前 MVP 没有单独的 `game_versions` 表，版本信息采用“任务 + manifest”的轻量模型：

| 领域对象 | 当前建模 | 说明 |
| --- | --- | --- |
| 游戏版本 | `generation_tasks.id` + `games.source_task_id` + `artifact_manifest.version` | 每次生成任务产生一个独立对象前缀 `games/{task_id}/`，等价于一个不可变构建版本 |
| 重新生成 | 新建 `generation_tasks` 和新的 `games` 草稿 | 保留原始 prompt、title、tags、asset_ids，避免覆盖旧产物 |
| Agent 日志 | `generation_tasks.logs` JSON 字符串 | 记录 agent、phase、status、message、detail，用于 Create 页面展示 |
| 产物清单 | `generation_tasks.artifact_manifest` JSON 字符串 + `games.manifest_url` | DB 保存一份快照，远程对象存储保存 `metadata.json` |
| 发布状态 | `games.status` + `published_at` | `draft` 不进入 Home，`published` 可被公开列表和 Play 计数使用 |
| 素材归属 | `uploaded_assets.user_id` + `task_id` | 上传后先归属用户，生成时绑定任务并复制到游戏 bundle |

选择轻量模型的原因：

- MVP 每次生成都是完整 HTML5 bundle，不需要做二进制增量版本。
- `task_id` 与对象前缀一一对应，删除和排障更直观。
- 对评审来说，能通过 `generation_tasks` 追踪 prompt、Agent 日志、manifest 和最终 game。

后续如果要支持“一个游戏多版本发布、回滚、差异对比”，应新增：

```text
game_versions/
  id
  game_id
  source_task_id
  version_number
  play_url
  manifest_url
  cover_url
  status
  created_at
```

届时 `games` 保存当前发布指针，`game_versions` 保存历史版本。

### 7.4 关键数据一致性规则

- `games.source_task_id` 关联生成任务 id，用于追踪游戏来源和删除对象产物。
- `generation_tasks.result_game_id` 指向生成成功后的游戏 id。
- 删除任务历史时：
  - 删除 `artifact_manifest.storage.objects` 中记录的对象。
  - 删除 `games/{task_id}/` 前缀下的对象。
  - 删除关联游戏、点赞、收藏和标签关系。
- 删除游戏时：
  - 清理点赞、收藏和标签关系。
  - 如果能找到源任务，则清理源任务对象产物并将 `result_game_id` 置空。

## 8. 对象存储与远程资源协议

### 8.1 存储抽象

后端通过 `ObjectStorage` 屏蔽 local 和 MinIO 差异：

| provider | 写入位置 | 浏览器访问方式 |
| --- | --- | --- |
| `local` | `STORAGE_ROOT/{bucket}/{key}` | `PUBLIC_ASSET_BASE_URL/{bucket}/{key}`，由 FastAPI `/assets` 提供 |
| `minio` | MinIO bucket object key | `OBJECT_STORAGE_PUBLIC_BASE_URL/{key}` |

### 8.2 游戏包对象协议

生成任务 id 也是对象前缀 id：

```text
games/{task_id}/
  index.html
  metadata.json
  cover.svg
  assets/
    {uploaded-file-name}
```

最小 bundle 契约：

| 文件 | 必须 | 消费方 | 说明 |
| --- | --- | --- | --- |
| `index.html` | 是 | Play iframe | 单文件 HTML5 游戏入口，必须可直接通过 URL 打开 |
| `metadata.json` | 是 | 调试、验收、后续发布系统 | 记录 manifest、Agent、QA、storage objects、assets |
| `cover.svg` 或上传封面 | 是 | Home/Detail/Create | 作为游戏卡片封面 |
| `assets/*` | 否 | `index.html` | 上传素材复制后的相对资源 |

`metadata.json` 采用 `gameweb.bundle.v1` 结构，核心字段：

| 字段 | 说明 |
| --- | --- |
| `schema_version` | 当前为 `gameweb.bundle.v1` |
| `id` | 生成任务 id |
| `title` | 游戏标题 |
| `description` | 首页/详情展示简介，优先来自 manifest/GDD |
| `template` | 生成模板或 Agent 输出类型 |
| `entrypoint` | 当前固定 `index.html` |
| `agent` | Agent 模式、步骤、修复次数 |
| `gdd` | Design Agent 输出的游戏设计文档 |
| `qa` / `qa_history` | QA Agent 静态检查结果 |
| `storage` | provider、bucket、public_base_url、objects |
| `assets` | 注入游戏包的上传素材元数据 |

### 8.3 Play 消费协议

Play 页面只依赖后端返回的 `GameDetailResponse`，不理解对象存储内部细节：

```json
{
  "id": "game-id",
  "title": "Meteor Dodge",
  "play_url": "http://localhost:9000/gameweb/games/task-id/index.html",
  "manifest_url": "http://localhost:9000/gameweb/games/task-id/metadata.json",
  "cover_url": "http://localhost:9000/gameweb/games/task-id/cover.svg",
  "status": "published"
}
```

消费规则：

- Play iframe 的 `src` 必须使用 `play_url`，不能拼接本地路径。
- “Remote artifact” 链接使用 `manifest_url`，方便验收查看实际对象存储 manifest。
- 游戏内部资源必须使用相对路径，例如 `assets/foo.png`。
- 如果 `play_url` 加载失败，Play 页面展示 iframe 错误状态，用户可返回详情或刷新。
- 发布和取消发布只改变 DB 中 `games.status`，不重写对象产物。
- 删除任务历史或删除游戏时，后端清理对应对象前缀，避免已删除历史继续占用 MinIO 数据。

### 8.4 上传素材注入协议

素材注入分两步：

1. 上传阶段：
   - 前端调用 `/api/assets/upload`。
   - 后端保存对象到 `uploads/{user_id}/{safe_name}`。
   - 数据库记录 `UploadedAsset.storage_path` 和 `file_url`。

2. 生成阶段：
   - 前端创建任务时提交 `asset_ids`。
   - 后端校验 `UploadedAsset.user_id == current_user.id`。
   - 后端读取上传对象内容。
   - 为每个素材分配安全相对路径 `assets/{safe_name}`。
   - `Programming Agent` 在 prompt/GDD 上下文中获得 `bundle_path`。
   - 产物发布时，素材被复制到 `games/{task_id}/assets/*`。
   - `metadata.json.assets[]` 补充最终 `object_key`、`url`、`content_type`、`size_bytes`。

LLM 或模板只能引用相对路径，例如：

```html
<img src="assets/player.png" alt="">
```

不应引用用户上传时的远程 `file_url`，这样可以保证游戏包自包含并可迁移。

### 8.5 Play URL 流转

MinIO 模式下用户点击 Play 的底层流转：

1. 前端进入 `/play/{game_id}`。
2. 前端请求 `GET /api/games/{game_id}`。
3. 后端从 `games.play_url` 返回类似：
   - `http://localhost:9000/gameweb/games/{task_id}/index.html`
4. 前端 iframe 的 `src` 设置为该 URL。
5. 浏览器直接向 MinIO 请求 `index.html`。
6. 游戏 HTML 内的相对资源 `assets/*` 继续从同一对象前缀加载。

MinIO 在当前项目中的本质是本地运行的 S3-compatible 对象存储模拟器。它不改变游戏内容格式，只负责以 bucket/key 形式保存和公开下载静态对象。

### 8.6 资源命名、缓存与清理

| 设计点 | 当前规则 | 原因 |
| --- | --- | --- |
| 对象前缀 | `games/{task_id}/` | task id 是 UUID，避免用户可预测路径和同名覆盖 |
| 游戏名 | 使用用户输入的 `title` 写入 `games.title` 和 manifest | 首页、详情和 Play 展示稳定，不使用 prompt 作为名称 |
| slug | `slugify(title)-{task_id[:8]}` | 保留可读性，同时避免重复 title 冲突 |
| 素材路径 | `assets/{safe_name}`，冲突时追加序号 | 允许 HTML 用简单相对路径引用 |
| 删除清理 | manifest objects + `games/{task_id}/` prefix | 即使 manifest 不完整，也尽量删除整个生成前缀 |
| 缓存策略 | 当前未设置显式 cache header | MVP 简化；生产可对不可变 task 前缀加长缓存 |

## 9. HTML5 多 Agent 设计

### 9.1 Agent 组织

当前生成入口是 `build_game_bundle(game_id, title, prompt, tags, assets)`，根据配置选择路径：

| 配置 | 行为 |
| --- | --- |
| `GENERATION_MODE=template` | 走本地模板生成，稳定、无需 LLM |
| `GENERATION_MODE=multi-agent` 且 `GENERATION_TARGET=html5` | 走 HTML5 多 Agent |
| `LLM_PROVIDER=openai-compatible` | Programming Agent 或 OpenAICompatibleAgent 调用真实 Chat Completions API |
| `LLM_PROVIDER=mock` | 使用本地模板模拟 Programming Agent |

多 Agent 组件：

| Agent | 职责 | 当前实现 |
| --- | --- | --- |
| Orchestrator | 调度设计、编程、QA，维护修复循环 | `Html5MultiAgentOrchestrator` |
| Design Agent | 根据 title、prompt、tags、assets 生成 GDD JSON | 规则化分类：quiz、arcade-dodger、clicker |
| Programming Agent | 根据 GDD 生成单文件 HTML5 游戏 | mock 时用模板；openai-compatible 时调用 LLM |
| QA Agent | 检查 HTML 是否满足基本可玩性和安全约束 | 静态检查，不启动浏览器 |
| Storage Agent | 保存游戏包对象并生成 manifest | 由 `ObjectStorage.publish_game_bundle` 承担 |
| Asset Agent | 校验、读取并复制上传素材 | 由 `generation_service` 承担 |

### 9.2 编排框架选型

| 方案 | 适用场景 | 在本项目中的取舍 |
| --- | --- | --- |
| OpenClaw | 如果需要完整 Agent 平台能力、复杂工具生态和外部任务编排 | 当前 MVP 只需要固定 HTML5 生成链路，引入成本高于收益 |
| Hermes | 如果重点是多 Agent 通信协议、消息路由和长期自治 | 当前 Agent 是确定性顺序执行，不需要复杂消息总线 |
| Pi Agent | 如果需要特定平台生态或现成 Agent 能力 | 当前代码需要可控、可测试、可本地演示，未引入外部平台依赖 |
| LangGraph | 如果需要显式状态图、分支、循环、检查点和复杂恢复 | 后续适合迁移；当前只有 Design -> Programming -> QA -> repair loop，轻量状态机足够 |
| 自研轻量状态机 | 固定少量步骤、MVP 交付、可读性优先 | 当前采用，逻辑集中在 `Html5MultiAgentOrchestrator` 和 `generation_service` |

当前选择自研编排的原因：

- 流程短且稳定，只有一个主循环：Programming 失败后带 QA report 修复。
- 每一步都可以被普通 pytest 单元测试覆盖，不需要模拟复杂框架运行时。
- 后端任务状态已经由 `generation_tasks.status/progress/logs` 持久化，MVP 不需要额外 checkpoint 系统。
- 交付重点是“能生成简单游戏并保存产物”，不是展示通用 Agent 平台。

如果未来增加更多 Agent，例如素材理解、玩法平衡、代码审查、浏览器运行时 QA、内容安全审核，再迁移到 LangGraph 更合理。迁移时可将当前节点映射为：

```text
prepare_assets -> design -> program -> qa_static -> qa_runtime -> repair_decision -> store_bundle -> save_draft
```

### 9.3 多 Agent 流程

```mermaid
flowchart TD
  START[Create generation task] --> ASSET[Asset Agent: attach uploaded assets]
  ASSET --> DESIGN[Design Agent: create GDD JSON]
  DESIGN --> PROGRAM[Programming Agent: generate index.html]
  PROGRAM --> QA[QA Agent: static checks]
  QA -->|passed| BUNDLE[Build bundle manifest]
  QA -->|failed and attempts left| REPAIR[Orchestrator: pass QA report as repair context]
  REPAIR --> PROGRAM
  QA -->|failed and no attempts left| FAIL[Task failed]
  BUNDLE --> STORE[ObjectStorage: publish bundle]
  STORE --> DRAFT[Create Game status=draft]
  DRAFT --> DONE[Task succeeded]
```

### 9.4 Agent 状态机

当前生成任务状态机：

```mermaid
stateDiagram-v2
  [*] --> running: create task
  running --> running: prepare assets
  running --> running: design
  running --> running: programming
  running --> running: qa failed and retry remains
  running --> failed: qa failed / llm error / storage error
  running --> succeeded: bundle stored and draft saved
  succeeded --> [*]
  failed --> [*]
```

Agent 日志状态与任务状态分离：

- 任务状态只描述整体结果：`running`、`succeeded`、`failed`。
- Agent 日志描述每个阶段：`agent`、`phase`、`status`、`message`、`detail`。
- 这样前端可以展示“任务仍在 running，但 Asset Agent completed、Programming Agent running”的过程。

当前进度值是阶段性估算，不代表精确耗时百分比。它用于 UI 反馈和验收演示，不作为调度依据。

### 9.5 GDD 输出

Design Agent 输出 `GameDesignDocument`，包含：

- `title`
- `genre`
- `core_loop`
- `controls`
- `entities`
- `win_condition`
- `lose_condition`
- `visual_style`
- `acceptance_criteria`

当前类型识别规则：

| 输入关键词 | genre | 生成类型 |
| --- | --- | --- |
| `quiz`、`问答`、`知识` | `quiz` | 问答游戏 |
| `dodge`、`meteor`、`躲避`、`陨石` | `arcade-dodger` | 躲避游戏 |
| 其他 | `clicker` | 点击游戏 |

### 9.6 Programming Agent

Programming Agent 有两种实现：

- mock/template：
  - 根据 GDD 类型渲染本地 HTML 模板。
  - 适合稳定演示和无需 API key 的 MVP。
- openai-compatible：
  - 请求 `{LLM_BASE_URL}/chat/completions`。
  - 适配 OpenAI、DeepSeek 等兼容 Chat Completions 的服务。
  - system prompt 限制输出单个自包含 HTML，禁止外部脚本、fetch、WebSocket、远程 URL。
  - 若 QA 失败，会把 `failed_checks` 和 `repair_hints` 作为修复上下文再次调用。

DeepSeek 配置示例：

```dotenv
GENERATION_TARGET=html5
GENERATION_MODE=multi-agent
LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
LLM_API_KEY=...
```

### 9.7 QA Agent

当前 QA Agent 是静态检查器，检查项包括：

- `index.html` 大小不超过 `GENERATION_MAX_HTML_BYTES`
- 文件以 `<!doctype html>` 开头
- 包含完整 `<html>` 和 `<body>`
- 包含内联交互脚本
- 页面包含 score 或分数反馈
- 包含 restart 或重新开始控制
- 有 canvas 或 button 作为交互表面
- 默认禁止外部网络能力：
  - `<script src=...>`
  - `<link href=...>`
  - `fetch(...)`
  - `XMLHttpRequest`
  - `WebSocket`
  - `import(...)`
  - `http://` 或 `https://`

限制说明：

- 当前不会真实打开浏览器。
- 当前不会验证游戏是否真的能完整通关。
- 当前不会运行 Playwright 或 canvas 像素检查。
- `GENERATION_QA_RUNTIME_CHECK` 是预留配置，当前 MVP 未启用真实运行时 QA。

## 10. 配置设计

后端配置只由后端读取，默认文件为 `backend/.env`。不要提交真实密钥。

### 10.1 必要配置

| 变量 | 说明 | 本地默认 |
| --- | --- | --- |
| `DATABASE_URL` | SQLAlchemy 数据库连接 | `sqlite:///./data/gameweb.db` |
| `JWT_SECRET` | JWT 签名密钥 | 本地必须修改示例值 |
| `FRONTEND_ORIGIN` | CORS 前端来源 | `http://localhost:5173` |
| `OBJECT_STORAGE_PROVIDER` | `local` 或 `minio` | Docker 中为 `minio` |
| `OBJECT_STORAGE_BUCKET` | bucket 名 | `gameweb` |

### 10.2 MinIO 配置

| 变量 | 说明 |
| --- | --- |
| `OBJECT_STORAGE_ENDPOINT_URL` | 后端访问 MinIO 的地址。Docker 内为 `http://minio:9000` |
| `OBJECT_STORAGE_PUBLIC_BASE_URL` | 浏览器访问对象的公开地址。Docker 本机为 `http://localhost:9000/gameweb` |
| `OBJECT_STORAGE_ACCESS_KEY_ID` | MinIO access key |
| `OBJECT_STORAGE_SECRET_ACCESS_KEY` | MinIO secret key |
| `OBJECT_STORAGE_REGION` | region，默认 `us-east-1` |

### 10.3 LLM 配置

| 变量 | 说明 |
| --- | --- |
| `LLM_PROVIDER` | `mock`、`openai` 或 `openai-compatible` |
| `LLM_BASE_URL` | OpenAI-compatible API base URL |
| `LLM_MODEL` | 模型名称 |
| `LLM_API_KEY` | 真实 LLM key；`openai-compatible` 必填 |

### 10.4 生成配置

| 变量 | 说明 |
| --- | --- |
| `GENERATION_TARGET` | 当前为 `html5` |
| `GENERATION_MODE` | `template` 或 `multi-agent` |
| `GENERATION_MAX_REPAIR_ATTEMPTS` | QA 修复循环次数 |
| `GENERATION_MAX_HTML_BYTES` | 单个 HTML 文件大小限制 |
| `GENERATION_ALLOW_EXTERNAL_NETWORK` | 是否允许生成游戏外部联网，默认应为 `false` |
| `GENERATION_QA_RUNTIME_CHECK` | 运行时 QA 预留开关，当前未实际启用 |

## 11. 安全方案

### 11.1 认证与会话

- 使用 `Authorization: Bearer <JWT>` 作为 API 鉴权方式。
- JWT 使用 HS256 签名，并校验 `exp`。
- 密码使用 bcrypt 哈希，不在 API 响应中返回 `password_hash`。
- 当前 logout 接口会删除 cookie，但前端主要通过清理 localStorage 实现退出。

风险与建议：

- 当前 token 存在 localStorage，若发生 XSS 会有泄露风险。生产环境建议改为 HttpOnly Cookie + CSRF 防护，或缩短 access token 生命周期并引入 refresh token 轮换。
- `JWT_SECRET` 不能使用示例值，生产部署必须通过环境变量注入强随机密钥。

### 11.2 授权与对象级访问控制

- `GET /api/games` 只返回已发布游戏。
- 草稿游戏仅作者可通过详情接口查看。
- 发布、取消发布、删除游戏必须满足 `game.author_id == current_user.id`。
- 生成任务查询、删除、重试必须满足 `task.user_id == current_user.id`。
- 上传素材在注入生成任务时校验 `asset.user_id == current_user.id`。

### 11.3 上传安全

- 上传接口使用 MIME allowlist。
- 单文件大小由 `MAX_ASSET_UPLOAD_BYTES` 限制。
- 文件名会去掉路径部分，避免直接使用用户传入路径。
- 素材对象 key 按用户 id 隔离在 `uploads/{user_id}/`。

风险与建议：

- 当前主要依赖浏览器传入的 `content_type` 和扩展行为，生产环境建议增加文件头嗅探、SVG 清洗、病毒扫描或隔离下载策略。
- 当前允许 `image/svg+xml`，SVG 可能包含主动内容。若生产环境直接公开上传 SVG，建议改为禁用 SVG 或进行严格净化。

### 11.4 生成游戏运行隔离

- Play 页面使用 iframe 加载生成游戏。
- iframe 当前 sandbox 为 `allow-scripts allow-same-origin`。
- QA Agent 默认禁止生成 HTML 引用外部网络、外部脚本和动态请求。

风险与建议：

- `allow-same-origin` 会降低 sandbox 隔离强度。如果对象存储与主站不同源，风险相对可控；若未来同源托管，建议移除 `allow-same-origin` 或使用独立游戏资源域名。
- 生产环境建议为游戏资源域名设置独立 CSP，限制 `script-src`、`connect-src`、`frame-ancestors`。

### 11.5 CORS 与安全头

- 后端 CORS allowlist 包含 `FRONTEND_ORIGIN`、`localhost:5173`、`127.0.0.1:5173`。
- CORS 不是认证机制；真正的权限由 Bearer token 和后端授权检查完成。

后续建议：

- 生产环境收紧 `allow_methods` 和 `allow_headers`。
- 在后端或反向代理添加：
  - `X-Content-Type-Options: nosniff`
  - `Referrer-Policy`
  - `Permissions-Policy`
  - CSP
  - `frame-ancestors`
- 生产环境关闭公开 OpenAPI 文档或通过网关保护。

### 11.6 对象存储安全

- MinIO bucket 当前设置匿名下载，是为了浏览器 iframe 能直接加载游戏静态文件。
- 写入仍由后端使用 MinIO credentials 完成，浏览器不持有存储密钥。
- 删除任务和删除游戏会清理 `games/{task_id}/` 前缀。

风险与建议：

- 匿名下载意味着知道 URL 的人可以访问已发布或未发布产物对象。当前数据库控制页面可见性，但对象 URL 本身没有鉴权。
- 如果草稿游戏也需要严格私有，应改为后端签名 URL、私有 bucket 或代理鉴权下载。
- 不要把真实 MinIO 密钥、LLM key 或生产 `.env` 提交到仓库。

### 11.7 LLM 调用安全

- 前端不接触 LLM key。
- LLM key 仅后端读取。
- Programming Agent prompt 明确要求：
  - 单文件 HTML
  - inline CSS/JS
  - 禁止外部脚本和外部网络
  - 上传素材只能用相对 `bundle_path`
- QA Agent 会对外部网络模式做静态拦截。

风险与建议：

- LLM 输出仍属于不可信代码。生产环境需要更强的 sandbox、CSP、运行时测试和人工审核。
- 对 prompt injection 的防护当前主要依赖 system prompt 和 QA 静态检查，不能视为完整安全边界。

### 11.8 Prompt Injection 与任意代码执行控制

生成游戏的核心风险是：用户 prompt 或上传素材诱导 LLM 生成恶意 HTML/JS。当前 MVP 采用多层限制：

| 风险 | 当前控制 | 后续增强 |
| --- | --- | --- |
| Prompt 要求泄露密钥 | LLM key 只在后端环境变量中，prompt 不包含密钥 | 对 LLM 请求日志做脱敏，禁止把 `.env`、系统 prompt、内部错误详情拼入用户上下文 |
| Prompt 要求访问外网 | system prompt 禁止 fetch、WebSocket、外部 URL；QA 静态检查拦截外部网络模式 | CSP `connect-src 'none'`，运行时网络拦截 |
| Prompt 要求插入外部脚本 | QA 检查 `<script src>` 和 `<link href>` | CSP `script-src 'self'` 或只允许 inline hash |
| Prompt 要求读取主站 token | 游戏在 iframe 内运行，不通过 API 注入 token | 独立游戏域名，移除 `allow-same-origin`，使用更严格 sandbox |
| 生成无限循环或超大 HTML | `GENERATION_MAX_HTML_BYTES` 限制 HTML 大小 | 运行时超时检查、worker 隔离、Playwright 运行时 QA |
| 上传 SVG 主动内容 | MIME allowlist 允许但有风险提示 | 禁用 SVG 或净化 SVG |

当前不允许生成游戏直接调用后端 API。即使 HTML 内写入 fetch，QA 默认也会失败；如果未来开启 `GENERATION_ALLOW_EXTERNAL_NETWORK=true`，必须同步设计白名单域名、CSP 和运行时审计。

### 11.9 资源限制

| 资源 | 当前限制 | 说明 |
| --- | --- | --- |
| 上传文件大小 | `MAX_ASSET_UPLOAD_BYTES` | 默认 10MB |
| 上传 MIME 类型 | `ALLOWED_ASSET_CONTENT_TYPES` | 图片、视频、文本、JSON |
| HTML 文件大小 | `GENERATION_MAX_HTML_BYTES` | 默认 500KB |
| 并发生成任务 | `ThreadPoolExecutor(max_workers=2)` | 限制本进程内同时生成数量 |
| 外部网络 | `GENERATION_ALLOW_EXTERNAL_NETWORK=false` | QA 静态阻止外链和请求 |
| LLM 请求超时 | `httpx.Client(timeout=60)` | 防止单次模型调用无限等待 |

MVP 尚未实现按用户限流、全局队列长度限制和对象存储配额。生产环境建议按用户和 IP 增加 rate limit，并对 `uploads/` 和 `games/` 前缀统计配额。

## 12. 模块边界与代码结构

```text
backend/
  app/
    agents/             # 模板、OpenAI-compatible、多 Agent HTML5 生成
    routers/            # FastAPI REST 路由
    services/           # 业务服务：auth、game、generation
    storage/            # local/MinIO 对象存储适配
    config.py           # backend/.env 配置
    database.py         # SQLAlchemy engine/session
    models.py           # ORM 模型
    schemas.py          # Pydantic DTO
frontend/
  src/
    api/                # API client 封装
    components/         # Layout、GameCard、TaskProgress 等
    pages/              # Home、Detail、Play、Create、Saved、Auth
docs/
  acceptance-criteria.md
  test-design.md
  system-design.md
```

模块职责：

- Router 只做 HTTP 入参、鉴权依赖和异常映射。
- Service 承担业务规则和数据库更新。
- Agent 只负责生成 bundle，不直接操作数据库。
- ObjectStorage 只负责对象读写、删除和 URL 生成。
- Frontend API 层封装 token、fetch、错误处理，页面组件负责 UI 状态。

## 13. 失败恢复设计

### 13.1 失败场景与当前恢复方式

| 失败场景 | 触发点 | 当前行为 | 用户可恢复方式 | 后续增强 |
| --- | --- | --- | --- | --- |
| 上传失败 | `/api/assets/upload` MIME 不允许、文件过大、对象存储不可用 | API 返回 415/413/错误信息，前端展示错误 | 换文件或减小文件后重新上传 | 文件头校验、断点上传、上传重试 |
| 模型调用失败 | LLM API key 缺失、超时、网络错误、模型返回异常 | 任务标记 `failed`，写入 `error_message` | 点击 retry，使用原始 prompt/title/tags/assets 创建新任务 | 指数退避、模型降级、失败分类 |
| 模型输出不稳定 | HTML 不完整、缺少交互、外部网络引用 | QA 失败后进入 repair loop；超过次数后任务 failed | 修改 prompt 或 retry | 运行时 QA、模板兜底、人工审核 |
| 构建失败 | Agent 抛异常、bundle 缺少必要文件 | 任务 failed，manifest 写入 error | retry 或重新创建任务 | 构建阶段拆分检查点 |
| 存储失败 | MinIO 未启动、bucket 不存在、权限错误 | 任务 failed，错误写入 `error_message` | 修复 MinIO 配置后 retry | 存储健康检查、启动前探测 |
| 草稿保存失败 | DB 写入失败、tag 唯一约束冲突 | 任务 failed 或请求异常 | 修复数据后 retry | 事务拆分和幂等 tag upsert |
| 发布失败 | 非作者、游戏不存在、封面不合法 | API 返回 403/404/413/415 | 更换封面、用作者账号重试 | 发布前校验和更细错误码 |
| Play 加载失败 | `play_url` 对象不存在、MinIO 不可达、匿名下载未开启 | Play 页面显示 iframe 错误或浏览器加载失败 | 检查 MinIO、重新发布/重新生成 | Play 前健康检查、签名 URL 刷新 |
| 删除失败 | DB 或对象存储删除中断 | API 返回错误；可能留下对象残留 | 重试删除 | 后台垃圾回收任务 |

### 13.2 任务失败状态

生成任务失败时，后端会：

- 设置 `generation_tasks.status = "failed"`。
- 保留或提升 `progress`，让前端知道任务已经终止。
- 写入 `error_message`。
- 写入最小 `artifact_manifest`：

```json
{
  "schema_version": "gameweb.bundle.v1",
  "error": "failure reason"
}
```

- 将 `logs` 简化为 queued 和 failed 记录，避免前端误判为成功。

### 13.3 幂等与数据清理

当前幂等策略：

- retry 不复用旧任务，而是创建新任务，避免覆盖旧失败证据。
- 对象 key 使用 `task_id` 前缀，新旧任务产物互不覆盖。
- 删除任务历史时，按 manifest object keys 和 `games/{task_id}/` prefix 双路径清理。
- 删除游戏时，清理点赞、收藏、标签关系，并尝试清理源任务产物。

当前不足：

- 没有独立 outbox 或后台补偿任务；如果对象删除失败但 DB 删除成功，可能出现孤儿对象。
- 进程内线程池任务在后端重启时不会自动恢复。
- 没有任务租约和 worker 心跳。

生产化建议：

- 引入持久化队列和 worker。
- 增加 `generation_tasks` 的 `started_at`、`finished_at`、`retry_of_task_id`、`failure_code`。
- 增加对象存储垃圾回收：扫描 `games/{task_id}/` 前缀，删除没有 DB 引用的对象。
- 对发布操作增加幂等语义：重复 publish 已发布游戏返回当前状态，而不是重复更新。

## 14. 可观测性与演示证据

### 14.1 当前可观测数据

| 类型 | 记录位置 | 内容 | 用途 |
| --- | --- | --- | --- |
| 用户操作 | 浏览器 UI 状态 + API 请求 | 登录、上传、生成、发布、播放、收藏 | 手工验收和问题复现 |
| API 错误 | FastAPI 响应状态码和 detail | 401/403/404/413/415 等 | 前端错误提示和调试 |
| 任务状态 | `generation_tasks.status/progress/error_message` | running/succeeded/failed、进度、失败原因 | Create 页面任务进度 |
| Agent 日志 | `generation_tasks.logs` | agent、phase、status、message、detail | 展示各 Agent 执行记录 |
| Agent 输入摘要 | `prompt/title/input_tags/input_asset_ids` | 用户原始输入和素材引用 | retry、审计、复现 |
| Agent 输出 | `artifact_manifest.gdd/qa/qa_history/agent` | GDD、QA 检查、修复次数、模式 | 评估生成过程 |
| 存储证据 | `artifact_manifest.storage.objects` | object key、URL、content type、size | 验证产物真实写入对象存储 |
| 运行证据 | `games.play_url/manifest_url/play_count` | Play iframe URL、manifest 链接、播放次数 | 验证 Play 远程加载 |

### 14.2 Agent 日志结构

当前日志是 JSON 数组，单条结构：

```json
{
  "agent": "Programming Agent",
  "phase": "programming",
  "status": "completed",
  "message": "Programming completed",
  "detail": "html5-llm bundle, 1 repair attempt"
}
```

日志设计原则：

- `agent` 用于分组展示。
- `phase` 用于定位阶段。
- `status` 用于 UI 状态样式。
- `message` 给用户看，应短且稳定。
- `detail` 记录验收或调试所需的补充信息。

### 14.3 当前缺口与建议

| 缺口 | 影响 | 建议 |
| --- | --- | --- |
| 无结构化服务端日志规范 | 难以跨请求追踪任务 | 增加 request_id/task_id/user_id 结构化日志 |
| 无 metrics | 不知道生成耗时、失败率、LLM 成本趋势 | 增加 Prometheus 或简单统计 API |
| 无运行时 QA 证据 | 只能证明静态检查通过 | Playwright 截图、console log、canvas 像素检查 |
| 无审计日志表 | 用户删除/发布等操作难追踪 | 新增 `audit_logs` 表 |
| LLM 输入输出未完整持久化 | 难复现模型问题 | 保存脱敏后的 prompt、GDD、LLM response 摘要 |

### 14.4 建议提交的演示证据

```text
docs/evidence/
  backend-tests.txt
  frontend-tests.txt
  docker-compose-start.txt
  generation-task-succeeded.json
  game-manifest.json
  screenshots/
    home.png
    create-task-progress.png
    create-publication-control.png
    play-iframe.png
    saved-games.png
```

这些证据不是运行必需文件，但可以帮助评审确认“生成过程可追踪、产物真实存在、Play 使用远程 URL”。

## 15. 已知问题与后续计划

### 15.1 已知问题

| 编号 | 问题 | 影响 | 建议 |
| --- | --- | --- | --- |
| K-01 | QA Agent 只做静态检查 | 无法发现运行时 JS 错误、布局遮挡、canvas 空白 | 增加 Playwright runtime QA |
| K-02 | JWT 存 localStorage | XSS 场景下 token 可被读取 | 改 HttpOnly Cookie 或短 token + refresh |
| K-03 | MinIO bucket 匿名下载 | 草稿产物如果 URL 泄露可被访问 | 私有 bucket + 签名 URL |
| K-04 | SQLite 单文件数据库 | 并发写入和迁移能力有限 | 生产改 PostgreSQL |
| K-05 | 无正式迁移工具 | schema 变化依赖兼容函数和 create_all | 引入 Alembic |
| K-06 | LLM 输出质量不可控 | 复杂游戏生成可能失败或体验不稳定 | 增加模板库、运行时测试、人工审核 |
| K-07 | 上传 SVG 风险 | SVG 可能携带主动内容 | 禁用 SVG 或引入净化 |
| K-08 | 任务进度靠前端轮询 | 实时性一般，任务多时请求增加 | 引入 SSE/WebSocket |
| K-09 | 生成执行器仅进程内线程池 | 后端重启会中断运行中任务 | 引入队列系统，如 Redis Queue/Celery |
| K-10 | 当前无精细角色权限 | 只有作者级权限 | 增加 admin/reviewer 角色和审核流 |

### 15.2 推荐演进顺序

1. 引入 Alembic 和 PostgreSQL，稳定数据迁移能力。
2. 将生成任务迁移到持久化队列，支持失败恢复。
3. 增加 Playwright runtime QA，真正加载 `index.html` 并检查 console error、canvas 非空、按钮可点击。
4. 将草稿游戏对象改为私有访问或签名 URL。
5. 加强前端 token 安全和后端安全头。
6. 扩展 Agent 能力：LLM Design Agent、素材语义分析、更多 HTML5 游戏模板。
7. 增加发布审核、举报和内容安全策略。

## 16. 验收映射

| 验收点 | 当前设计支撑 |
| --- | --- |
| 注册登录退出 | Auth API + JWT |
| Home 展示已发布游戏 | `GET /api/games` 过滤 `status=published` |
| 展示作者、简介、标签 | `GameListItem` 聚合 author、description、tags |
| 收藏列表 | `favorites` 表 + `/api/games/favorites` + Saved 页面 |
| Play 加载真实资源 | iframe `src=game.play_url` |
| Create 生成任务 | `/api/generation-tasks` + 后台生成服务 |
| 生成后默认未发布 | `Game.status=draft`, `published_at=None` |
| 发布/取消发布 | `/publish`、`/unpublish` |
| 删除历史联动删除产物 | `delete_generation_task_history` + `ObjectStorage.delete_prefix` |
| MinIO 模拟真实存储 | `OBJECT_STORAGE_PROVIDER=minio` + Docker Compose MinIO |
| 素材注入游戏设计 | 上传素材记录 + `bundle_path` 注入 + 复制进游戏包 |
| 多 Agent 记录 | `GenerationTask.logs` + manifest `agent/gdd/qa/qa_history` |
