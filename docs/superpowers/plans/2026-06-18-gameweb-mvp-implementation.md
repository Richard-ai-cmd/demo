# GameWeb MVP 实施计划

最后更新：2026-06-20

## 1. 目标

本计划用于说明 GameWeb MVP 在当前 main 分支上的实施组织、模块职责、交付步骤、验证方式和后续补强路线。它不再作为从零脚手架计划，而是作为当前项目交付执行文档。

交付目标：

- 能通过 Docker Compose 启动 frontend、backend、MinIO。
- 能注册/登录/退出。
- 能浏览、搜索、筛选、收藏、游玩已发布游戏。
- 能在 Create 页面上传素材、创建生成任务、查看 Agent 过程、生成草稿游戏。
- 能在 Create 页面发布/取消发布/删除游戏。
- Play 通过对象存储 `play_url` 运行游戏。
- 文档覆盖规格、系统设计、测试设计、验收标准。

## 2. 当前技术栈

| 层 | 技术 |
| --- | --- |
| 前端 | React、Vite、TypeScript、React Router、lucide-react、Vitest、Testing Library、Playwright |
| 后端 | FastAPI、SQLAlchemy、Pydantic、python-jose、passlib/bcrypt、pytest |
| 数据库 | SQLite，当前提交包含 `data/gameweb.db` 快照 |
| 对象存储 | local provider + MinIO provider，Docker 默认 MinIO |
| Agent | HTML5 自研 Orchestrator、Design Agent、Programming Agent、QA Agent |
| LLM | `mock` 或 `openai-compatible`，DeepSeek 走 OpenAI-compatible |

## 3. 当前文件结构

```text
GameWeb/
  README.md
  docker-compose.yml
  data/
    gameweb.db
  minio-data/
  docs/
    acceptance-criteria.md
    system-design.md
    test-design.md
    superpowers/
      specs/
        2026-06-18-gameweb-mvp-design.md
      plans/
        2026-06-18-gameweb-mvp-implementation.md
  backend/
    .env.example
    Dockerfile
    requirements.txt
    app/
      main.py
      config.py
      database.py
      dependencies.py
      models.py
      schemas.py
      seed.py
      routers/
      services/
      storage/
      agents/
    tests/
  frontend/
    Dockerfile
    package.json
    src/
      api/
      components/
      pages/
      styles/
      tests/
    e2e/
```

## 4. 模块职责

### 4.1 Backend

| 文件/目录 | 职责 |
| --- | --- |
| `app/main.py` | 创建 FastAPI app、CORS、静态 assets、路由挂载、健康检查 |
| `app/config.py` | 读取 `backend/.env` 或 `GAMEWEB_ENV_FILE` 指向的 dotenv |
| `app/database.py` | SQLAlchemy engine/session、SQLite schema 兼容处理 |
| `app/dependencies.py` | Bearer JWT 当前用户和可选用户依赖 |
| `app/models.py` | ORM 表：users、games、tags、tasks、likes、favorites、uploaded_assets |
| `app/schemas.py` | API 请求/响应 DTO |
| `app/routers/auth.py` | 注册、登录、退出、me |
| `app/routers/games.py` | 列表、标签、mine、favorites、详情、play、like、favorite、publish、unpublish、delete |
| `app/routers/generation.py` | 创建任务、列表、详情、删除、retry |
| `app/routers/assets.py` | 上传素材 |
| `app/services/auth_service.py` | 密码哈希、JWT、注册、登录 |
| `app/services/game_service.py` | 游戏查询、可见性、发布状态、收藏点赞、删除 |
| `app/services/generation_service.py` | 任务生命周期、素材注入、Agent 调用、草稿保存、历史删除 |
| `app/storage/object_storage.py` | local/MinIO 对象读写、删除、bundle 发布 |
| `app/agents/` | 模板生成、OpenAI-compatible LLM、多 Agent HTML5 生成 |

### 4.2 Frontend

| 文件/目录 | 职责 |
| --- | --- |
| `src/api/client.ts` | API base URL、Bearer token、错误封装 |
| `src/api/auth.ts` | auth API |
| `src/api/games.ts` | game、publish、favorite、delete API |
| `src/api/generation.ts` | generation task API |
| `src/api/assets.ts` | multipart upload API |
| `src/components/Layout.tsx` | 全局导航、登录状态、退出 |
| `src/components/GameCard.tsx` | Home/Saved 游戏卡片 |
| `src/components/TaskProgress.tsx` | 任务进度、Agent 日志、manifest 摘要 |
| `src/pages/HomePage.tsx` | 已发布游戏列表、搜索、标签、Saved 入口 |
| `src/pages/SavedPage.tsx` | 收藏列表 |
| `src/pages/GameDetailPage.tsx` | 详情、点赞、收藏、Play |
| `src/pages/PlayPage.tsx` | iframe 加载 `play_url` |
| `src/pages/CreatePage.tsx` | 生成表单、上传、任务历史、发布控制 |
| `src/styles/global.css` | 应用视觉样式和响应式布局 |

## 5. 实施阶段与完成情况

### 阶段 1：基础工程

状态：已完成。

交付内容：

- FastAPI app、React/Vite app。
- Dockerfile 和 Docker Compose。
- 后端 `.env.example`。
- SQLite 数据快照和 MinIO 数据快照。

验证：

- `docker compose up --build`
- `GET /api/health`

### 阶段 2：认证与用户

状态：已完成。

交付内容：

- 邮箱注册、登录、退出、当前用户。
- JWT Bearer 鉴权。
- 前端登录/注册表单和 ProtectedRoute。

验证：

- `backend/tests/test_auth.py`
- `frontend/src/tests/auth-validation.test.tsx`
- 手工注册新用户并登录。

### 阶段 3：游戏浏览、详情、收藏

状态：已完成。

交付内容：

- Home 已发布游戏列表。
- 标签列表、搜索、筛选。
- Detail 信息展示、点赞、收藏。
- Saved 收藏列表。
- Play 计数。

验证：

- `backend/tests/test_games.py`
- `frontend/src/tests/home.test.tsx`
- `frontend/src/tests/detail.test.tsx`
- `frontend/src/tests/saved.test.tsx`

### 阶段 4：Play 与对象存储

状态：已完成。

交付内容：

- local/MinIO ObjectStorage。
- Docker Compose MinIO + bucket 初始化 + 匿名下载。
- Play iframe 加载 `game.play_url`。
- Remote artifact 链接到 manifest。

验证：

- `backend/tests/test_storage.py`
- `frontend/src/tests/play.test.tsx`
- 手工检查 iframe `src` 是否为 MinIO/local 对象 URL。

### 阶段 5：Create、素材和生成任务

状态：已完成。

交付内容：

- 素材上传 API。
- Create 表单和素材上传。
- 创建任务后自动显示 task progress。
- 任务轮询、status_message、Agent 日志。
- retry 使用原始 prompt/title/tags/assets。
- task history 删除联动删除游戏和对象。

验证：

- `backend/tests/test_generation.py`
- `backend/tests/test_assets.py`
- `frontend/src/tests/create.test.tsx`

### 阶段 6：HTML5 多 Agent 和 LLM

状态：已完成 MVP。

交付内容：

- `Html5MultiAgentOrchestrator`。
- `DesignAgent` 输出 GDD。
- `ProgrammingAgent` 支持 mock/template 和 OpenAI-compatible。
- `QAAgent` 静态检查和修复循环。
- manifest 写入 agent、gdd、qa、qa_history、assets、storage。
- DeepSeek 通过 OpenAI-compatible 配置接入。

限制：

- QA 不实际启动浏览器。
- Design Agent 当前是规则化分类，不是 LLM Design Agent。

验证：

- `backend/tests/test_html5_multi_agent.py`
- `backend/tests/test_llm_agent.py`

### 阶段 7：发布控制和删除

状态：已完成。

交付内容：

- 生成后默认 draft。
- Create 页面独立 Published games/Publication control。
- Publish 支持上传封面。
- Unpublish 变回 draft。
- Delete 从发布控制删除游戏。
- 删除 task history 删除关联游戏和 MinIO/local 产物。

验证：

- `backend/tests/test_games.py`
- `frontend/src/tests/create.test.tsx`
- 手工在 Create 页面发布/取消发布/删除。

### 阶段 8：文档交付

状态：进行中，当前轮次重组完成。

交付内容：

- README：启动、MinIO、LLM、DeepSeek、数据快照说明。
- `docs/system-design.md`：系统设计。
- `docs/superpowers/specs/...`：MVP 规格。
- `docs/superpowers/plans/...`：实施计划。
- `docs/test-design.md`：测试设计。
- `docs/acceptance-criteria.md`：验收标准，当前工作区显示删除状态，需要确认是否恢复或重写。

## 6. 当前必要运行配置

### 6.1 后端本地配置

复制：

```bash
cp backend/.env.example backend/.env
```

必要项：

```dotenv
DATABASE_URL=sqlite:///./data/gameweb.db
JWT_SECRET=change-me-in-local-env
FRONTEND_ORIGIN=http://localhost:5173
OBJECT_STORAGE_PROVIDER=minio
OBJECT_STORAGE_BUCKET=gameweb
OBJECT_STORAGE_ENDPOINT_URL=http://localhost:9000
OBJECT_STORAGE_PUBLIC_BASE_URL=http://localhost:9000/gameweb
LLM_PROVIDER=mock
```

### 6.2 Docker Compose

```bash
docker compose up --build
```

服务：

- frontend: `http://localhost:5173`
- backend: `http://localhost:8000`
- MinIO API: `http://localhost:9000`
- MinIO Console: `http://localhost:9001`

注意：

- 如果 5173 或 9000 端口被占用，需要停止占用进程或调整 compose ports。
- `minio-init` 会等待 MinIO 可用后创建 bucket。

### 6.3 DeepSeek 配置

```dotenv
GENERATION_TARGET=html5
GENERATION_MODE=multi-agent
LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
LLM_API_KEY=<your-key>
```

## 7. 验证计划

### 7.1 后端

```bash
cd backend
pytest -v
```

重点覆盖：

- auth
- games
- generation
- storage
- assets
- config
- database migrations/compatibility
- LLM agent
- HTML5 multi-agent

### 7.2 前端

```bash
cd frontend
npm run build
npm test -- --run
```

重点覆盖：

- Login/Register validation
- Home/Saved/Detail/Play
- Logout
- Create task process and publication control

### 7.3 E2E

```bash
cd frontend
npm run e2e
```

前置条件：

- backend 运行中。
- frontend 运行中。
- 数据快照或测试数据可用。

### 7.4 手工验收

1. 启动 Docker Compose。
2. 打开 Home，确认有发布游戏。
3. 登录或注册。
4. 收藏一个游戏，进入 Saved 确认存在。
5. 进入 Play，确认 iframe `src` 是对象存储 URL。
6. 进入 Create，上传素材，输入 title/prompt/tags。
7. 点击 Generate，确认自动显示 generation task。
8. 等待任务成功，确认游戏为 Draft。
9. 上传封面并 Publish。
10. 回 Home 确认新游戏可见。
11. Unpublish 后确认 Home 不可见。
12. 删除 task history 或 publication game，确认对象产物被清理。

## 8. 后续补强计划

### P0/P1：交付前必须稳定

- 确认 `docs/acceptance-criteria.md` 是否需要恢复或重写。
- 确认当前 `data/gameweb.db` 和 `minio-data/` 快照与 README 描述一致。
- 完整跑后端和前端测试。
- 处理 Docker base image 拉取失败说明或替代镜像策略。

### P2：MVP 后增强

- Playwright runtime QA 加入生成流程。
- 持久化队列替代线程池。
- PostgreSQL + Alembic。
- 私有 bucket + 签名 URL。
- Agent 输入输出脱敏审计。
- 真实 LLM Design Agent。

### P3：生产化

- 内容审核和举报。
- 角色权限和管理后台。
- 游戏版本回滚。
- 成本统计。
- CDN、缓存和对象生命周期策略。

## 9. 完成定义

项目达到当前 MVP 完成状态需要满足：

- `docker compose up --build` 可以启动。
- 后端测试通过。
- 前端 build 和测试通过。
- README 能指导他人从 GitHub pull 后运行。
- Home、Saved、Detail、Play、Create 主流程可手工演示。
- MinIO 中存在对应游戏对象，Play 从 MinIO/local 远程 URL 加载。
- 生成任务可展示 Agent 执行记录。
- 文档能解释架构、数据模型、Agent 编排、远端产物协议、安全、失败恢复和可观测性。
