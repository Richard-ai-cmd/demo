# GameWeb MVP 测试设计文档

最后更新：2026-06-20

## 1. 测试目标

测试目标是验证 GameWeb MVP 的核心交付闭环真实可运行：

```text
注册/登录
  -> Home 浏览已发布游戏
  -> Detail 点赞/收藏
  -> Saved 查看收藏
  -> Play 从对象存储 play_url 加载游戏
  -> Create 上传素材并生成草稿
  -> Publish 发布到 Home
  -> Unpublish/Delete 清理状态和产物
```

重点验证：

- API 鉴权和对象级授权正确。
- Home/Detail/Saved/Play/Create 主流程可用。
- 生成任务记录真实状态、进度、Agent 日志和 manifest。
- 游戏产物写入 local 或 MinIO 对象存储。
- Play iframe 使用后端返回的 `play_url`。
- 生成结果默认 draft，发布后才进入 Home。
- 删除任务历史和删除游戏时清理数据库关系和对象产物。

## 2. 测试范围

### 2.1 范围内

- 注册、登录、退出、当前用户。
- JWT Bearer 鉴权。
- 游戏列表、搜索、标签筛选、详情。
- 点赞、收藏、收藏列表。
- Play iframe、Remote artifact、play count。
- Create 表单、素材上传、任务创建、任务轮询。
- Agent 日志展示和 manifest 内容。
- 发布、取消发布、封面上传、删除游戏。
- 任务历史删除和对象存储清理。
- local storage provider 和 MinIO provider。
- mock/template 与 OpenAI-compatible LLM Agent 的接口行为。
- Docker Compose 启动和 MinIO bucket 初始化。

### 2.2 范围外

- 真实 LLM 游戏质量主观评分。
- 浏览器中真实运行时 QA 自动化，当前只验证 Play 页面加载。
- 高并发压测。
- 生产级私有对象访问。
- 第三方 OAuth。
- 云上 S3/R2/OSS 兼容性。
- 生产安全渗透测试。

## 3. 测试类型

| 类型 | 工具 | 目标 |
| --- | --- | --- |
| 后端单元测试 | pytest | 验证服务函数、模型、Agent、存储适配器 |
| 后端接口测试 | pytest + FastAPI TestClient | 验证 REST API、鉴权、状态码、响应结构 |
| 前端组件测试 | Vitest + Testing Library | 验证页面渲染、交互、API 调用和状态展示 |
| E2E 测试 | Playwright | 验证跨页面主流程 |
| 手工验收 | 浏览器 + Docker + MinIO Console | 验证真实启动、远程资源加载、对象产物 |

## 4. 测试环境

### 4.1 本地测试环境

- Python 3.11+
- Node.js 20+
- Docker Desktop
- Chromium/Chrome/Edge

### 4.2 后端测试配置

自动测试应使用隔离配置：

```dotenv
DATABASE_URL=sqlite:///:memory:
JWT_SECRET=test-secret
STORAGE_ROOT=<temporary-directory>
PUBLIC_ASSET_BASE_URL=http://testserver/assets
FRONTEND_ORIGIN=http://localhost:5173
OBJECT_STORAGE_PROVIDER=local
OBJECT_STORAGE_BUCKET=gameweb
LLM_PROVIDER=mock
GENERATION_MODE=multi-agent
GENERATION_TARGET=html5
```

### 4.3 Docker/MinIO 验收配置

Docker Compose 使用：

```dotenv
OBJECT_STORAGE_PROVIDER=minio
OBJECT_STORAGE_BUCKET=gameweb
OBJECT_STORAGE_ENDPOINT_URL=http://minio:9000
OBJECT_STORAGE_PUBLIC_BASE_URL=http://localhost:9000/gameweb
OBJECT_STORAGE_ACCESS_KEY_ID=minioadmin
OBJECT_STORAGE_SECRET_ACCESS_KEY=minioadmin
```

验收时浏览器应能直接访问：

```text
http://localhost:9000/gameweb/games/{task_id}/index.html
http://localhost:9000/gameweb/games/{task_id}/metadata.json
```

## 5. 后端测试设计

### 5.1 测试文件结构

```text
backend/tests/
  conftest.py
  test_health.py
  test_config.py
  test_cors.py
  test_database_migrations.py
  test_models.py
  test_auth.py
  test_games.py
  test_assets.py
  test_generation.py
  test_storage.py
  test_html5_multi_agent.py
  test_llm_agent.py
  test_seed.py
```

### 5.2 Health 与配置

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-HEALTH-001 | 健康检查 | `GET /api/health` | 200，`{"status":"ok"}` |
| BE-CONFIG-001 | 读取 backend `.env` | 默认配置 | 配置来源为 `backend/.env` |
| BE-CONFIG-002 | `GAMEWEB_ENV_FILE` 覆盖 | 指定 env 文件 | 使用指定文件 |
| BE-CORS-001 | CORS 来源 | `FRONTEND_ORIGIN` | 允许配置来源 |

### 5.3 Auth

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-AUTH-001 | 注册成功 | 新邮箱、密码、昵称 | 201，返回用户信息 |
| BE-AUTH-002 | 重复注册 | 已存在邮箱 | 409 |
| BE-AUTH-003 | 登录成功 | 正确邮箱密码 | 200，返回 Bearer token |
| BE-AUTH-004 | 登录失败 | 错误密码 | 401 |
| BE-AUTH-005 | 当前用户 | Bearer token | 200，返回当前用户 |
| BE-AUTH-006 | 未登录访问当前用户 | 无 token | 401 |
| BE-AUTH-007 | 退出 | `POST /api/auth/logout` | 200 |

关键断言：

- `password_hash` 不出现在响应中。
- 数据库存储的密码不是明文。
- 无效 token 返回 401。

### 5.4 Games

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-GAME-001 | 已发布列表 | `GET /api/games` | 只返回 `published` |
| BE-GAME-002 | 搜索 | `q=keyword` | 匹配 title 或 description |
| BE-GAME-003 | 标签筛选 | `tag=Arcade` | 只返回包含标签的游戏 |
| BE-GAME-004 | 标签列表 | `GET /api/games/tags` | 只返回已发布游戏标签 |
| BE-GAME-005 | 我的游戏 | 登录后 `GET /api/games/mine` | 返回当前用户 draft/published |
| BE-GAME-006 | 收藏列表 | `GET /api/games/favorites` | 返回当前用户收藏的 published |
| BE-GAME-007 | 草稿详情作者可见 | 作者 token + draft id | 200 |
| BE-GAME-008 | 草稿详情非作者不可见 | 非作者 token + draft id | 404 |
| BE-GAME-009 | 播放计数 | `POST /play` | published 游戏 play_count +1 |
| BE-GAME-010 | 点赞切换 | 连续两次 like | True 后 False |
| BE-GAME-011 | 收藏切换 | 连续两次 favorite | True 后 False |
| BE-GAME-012 | 发布草稿 | 作者 `POST /publish` | status=published，published_at 有值 |
| BE-GAME-013 | 取消发布 | 作者 `POST /unpublish` | status=draft，published_at=null |
| BE-GAME-014 | 上传封面发布 | multipart cover | cover_url 更新 |
| BE-GAME-015 | 删除游戏 | 作者 DELETE | game、likes、favorites、tags 关系清理 |
| BE-GAME-016 | 非作者发布/删除 | 非作者 token | 403 |

关键断言：

- Home 列表不包含 draft。
- 收藏列表不包含已取消发布游戏。
- 发布/删除操作必须校验作者。

### 5.5 Assets

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-ASSET-001 | 上传图片成功 | image/png 或 image/jpeg | 返回 id、file_url |
| BE-ASSET-002 | 未登录上传 | 无 token | 401 |
| BE-ASSET-003 | 不支持类型 | 非 allowlist MIME | 415 |
| BE-ASSET-004 | 文件过大 | 超过 `MAX_ASSET_UPLOAD_BYTES` | 413 |
| BE-ASSET-005 | 文件名路径清理 | `../foo.png` | storage key 不穿越 |

关键断言：

- 对象 key 在 `uploads/{user_id}/` 下。
- 生成任务只能使用当前用户拥有的 asset。

### 5.6 Storage

| 用例 ID | 用例 | provider | 期望 |
| --- | --- | --- | --- |
| BE-STORAGE-001 | put/read/delete object | local | 内容一致，可删除 |
| BE-STORAGE-002 | delete_prefix | local | 只删除 bucket 内目标前缀 |
| BE-STORAGE-003 | publish bundle | local | 生成 play_url、manifest_url、cover_url |
| BE-STORAGE-004 | manifest objects | local | metadata 记录 key、url、content_type、size |
| BE-STORAGE-005 | MinIO client config | minio | endpoint/access key 配置正确 |
| BE-STORAGE-006 | MinIO 缺依赖提示 | minio + 缺依赖 | 抛出明确错误 |

关键断言：

- `games/{task_id}/index.html`、`metadata.json`、`cover.svg` 存在。
- 上传素材被复制到 `games/{task_id}/assets/*`。
- 删除任务历史后 `games/{task_id}/` 前缀被删除。

### 5.7 Generation

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-GEN-001 | 未登录创建任务 | 无 token | 401 |
| BE-GEN-002 | 创建任务成功 | title、prompt、tags | 201，status running 或最终 succeeded |
| BE-GEN-003 | title 必填 | 空 title | 422 |
| BE-GEN-004 | 成功后创建 draft | 成功任务 | game.status=draft |
| BE-GEN-005 | 任务列表 | 登录用户 | 只返回当前用户任务 |
| BE-GEN-006 | 任务详情授权 | 非 owner | 404 |
| BE-GEN-007 | retry | 原任务 | 新任务使用原始 prompt/title/tags/assets |
| BE-GEN-008 | 删除历史 | 成功任务 | 删除 task、关联 game、对象产物 |
| BE-GEN-009 | 失败任务 | 模拟异常 | status=failed，error_message 有值 |
| BE-GEN-010 | status_message | progress 阶段 | 返回 Task queued/Preparing assets/Generating bundle/Saving draft |

关键断言：

- 成功任务必须写 `result_game_id`。
- manifest 必须包含 `storage`、`agent`、`qa` 或对应模式元数据。
- Agent logs 是可解析 JSON。

### 5.8 HTML5 Multi-Agent

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-AGENT-001 | quiz 分类 | prompt 含 quiz/问答/知识 | GDD genre=quiz |
| BE-AGENT-002 | dodger 分类 | prompt 含 dodge/meteor/躲避 | GDD genre=arcade-dodger |
| BE-AGENT-003 | clicker 默认 | 普通 prompt | GDD genre=clicker |
| BE-AGENT-004 | Programming mock | mock provider | 生成 HTML |
| BE-AGENT-005 | Programming LLM | openai-compatible mock client | 调用 chat/completions |
| BE-AGENT-006 | QA 通过 | 合法 HTML | passed=true |
| BE-AGENT-007 | QA 外链失败 | HTML 含 fetch/http/script src | failed_checks 包含 external-network-blocked |
| BE-AGENT-008 | repair loop | 首次 QA 失败 | 带 QA report 重新 Programming |
| BE-AGENT-009 | asset 注入 | assets 带 bundle_path | HTML/manifest 可引用相对路径 |

关键断言：

- QA 是静态检查，不声称真实运行。
- manifest 记录 `repair_attempts` 和 `qa_history`。

## 6. 前端测试设计

### 6.1 测试文件结构

```text
frontend/src/tests/
  auth-validation.test.tsx
  logout.test.tsx
  home.test.tsx
  saved.test.tsx
  detail.test.tsx
  play.test.tsx
  create.test.tsx
frontend/e2e/
  mvp-flow.spec.ts
```

### 6.2 Auth/UI

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-AUTH-001 | 登录表单校验 | 空输入提交 | 显示校验错误 |
| FE-AUTH-002 | 登录成功 | mock token | token 保存，跳转 Home |
| FE-AUTH-003 | 登录失败 | mock 401 | 显示错误 |
| FE-AUTH-004 | 注册表单校验 | 非法邮箱/空密码 | 阻止提交 |
| FE-AUTH-005 | 退出 | 点击 Logout | token 清理，导航状态更新 |
| FE-AUTH-006 | ProtectedRoute | 未登录访问 Create | 跳转 Login |

### 6.3 Home/Saved

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-HOME-001 | 渲染游戏卡片 | mock games | 展示标题、作者、简介、标签 |
| FE-HOME-002 | 搜索 | 输入 q | 调用 `/api/games?q=...` |
| FE-HOME-003 | 标签筛选 | 点击 tag | 调用 `/api/games?tag=...` |
| FE-HOME-004 | Saved 入口 | 点击 Saved | 进入收藏列表 |
| FE-SAVED-001 | 收藏列表 | mock favorites | 展示收藏游戏 |
| FE-SAVED-002 | 空收藏 | mock 空 items | 展示空状态 |

### 6.4 Detail

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-DETAIL-001 | 详情加载 | mock game | 展示 title/author/description/tags |
| FE-DETAIL-002 | 点赞 | 点击 Like | 状态和计数更新 |
| FE-DETAIL-003 | 收藏 | 点击 Save | 状态和计数更新 |
| FE-DETAIL-004 | 未登录收藏 | mock 401 | 显示登录/错误提示 |
| FE-DETAIL-005 | Play 入口 | 点击 Play | 跳转 `/play/{id}` |

### 6.5 Play

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-PLAY-001 | 加载详情 | 打开 `/play/{id}` | 请求 game detail |
| FE-PLAY-002 | iframe src | API 返回 play_url | iframe src 等于 play_url |
| FE-PLAY-003 | sandbox | 渲染 iframe | 包含 sandbox |
| FE-PLAY-004 | play count | 页面加载 | 调用 recordPlay |
| FE-PLAY-005 | Restart | 点击 Restart | iframe key 刷新 |
| FE-PLAY-006 | manifest 链接 | 点击 Remote artifact | href 等于 manifest_url |

### 6.6 Create

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-CREATE-001 | 表单渲染 | 打开 Create | 显示 Title/Prompt/Tags/Assets/Generate |
| FE-CREATE-002 | title 必填 | 空 title 提交 | 显示错误 |
| FE-CREATE-003 | prompt 必填 | 空 prompt 提交 | 显示错误 |
| FE-CREATE-004 | 上传素材 | 选择文件 | 调用 uploadAsset，展示文件链接 |
| FE-CREATE-005 | 上传中提交 | assetUploadCount > 0 | 阻止生成 |
| FE-CREATE-006 | 点击 Generate | 提交成功 | 立即显示 task progress，并进入轮询 |
| FE-CREATE-007 | 任务日志 | logs 含 Agent entries | 展示各 Agent 记录 |
| FE-CREATE-008 | 成功任务 | result_game_id | 展示 Play/manifest 信息 |
| FE-CREATE-009 | 失败任务 | status failed | 展示 error 和 retry |
| FE-CREATE-010 | Task history | 点击历史任务 | 设置当前 task 并滚动到进度 |
| FE-CREATE-011 | Retry | 点击 retry | 调用 retry API |
| FE-CREATE-012 | Delete history | 点击删除 | 从 history 移除，关联 game 从管理列表移除 |
| FE-CREATE-013 | Published games | listMyGames | 多行展示 draft/published |
| FE-CREATE-014 | Publish | 点击 Publish | 调用 publish，状态更新 |
| FE-CREATE-015 | Unpublish | 点击 Unpublish | 调用 unpublish，状态更新 |
| FE-CREATE-016 | Upload cover | draft 上传封面 | publish 时 multipart 发送封面 |
| FE-CREATE-017 | Regenerate draft | 点击 Regenerate | 填充原始 prompt/title/tags 并滚动表单 |
| FE-CREATE-018 | Delete game | 点击删除游戏 | 调用 deleteGame，列表移除 |

## 7. E2E 测试设计

### 7.1 前置条件

- 后端运行在 `http://localhost:8000`。
- 前端运行在 `http://localhost:5173`。
- MinIO 运行在 `http://localhost:9000`。
- 数据快照或测试账号可用。

### 7.2 用例

| 用例 ID | 用例 | 步骤 | 期望 |
| --- | --- | --- | --- |
| E2E-001 | Home 浏览 | 打开 `/` | 游戏卡片可见 |
| E2E-002 | 登录 | 登录测试账号 | 导航显示登录态 |
| E2E-003 | 收藏 | 打开详情并收藏 | Saved 页面出现该游戏 |
| E2E-004 | Play | 点击 Play | iframe 加载 `play_url` |
| E2E-005 | Create draft | 创建生成任务 | 任务成功，Published games 出现 Draft |
| E2E-006 | Publish | 发布 draft | Home 出现新游戏 |
| E2E-007 | Unpublish | 取消发布 | Home 不再显示 |
| E2E-008 | Delete | 删除任务或游戏 | 列表移除 |

### 7.3 E2E 关键断言

- `iframe[src]` 包含 `/gameweb/games/` 或 `/assets/gameweb/games/`。
- generation task 面板在 Generate 后自动可见。
- 任务日志包含 Agent 名称。
- 发布前 Home 不显示 draft。
- 发布后 Home 显示 title。

## 8. 手工验收设计

### 8.1 手工验收记录表

| 序号 | 步骤 | 预期结果 | 实际结果 | 结论 |
| --- | --- | --- | --- | --- |
| 1 | `docker compose up --build` | frontend/backend/minio 启动 |  |  |
| 2 | 打开 Home | 有发布游戏卡片 |  |  |
| 3 | 注册或登录 | 成功进入登录态 |  |  |
| 4 | 搜索游戏 | 列表按关键字过滤 |  |  |
| 5 | 点击标签 | 标签筛选生效 |  |  |
| 6 | 打开 Detail | 显示作者、简介、标签、统计 |  |  |
| 7 | 点赞和收藏 | 状态可切换 |  |  |
| 8 | 打开 Saved | 收藏游戏出现 |  |  |
| 9 | 点击 Play | iframe 游戏可见 |  |  |
| 10 | 检查 iframe src | src 来自 `play_url` |  |  |
| 11 | 点击 Remote artifact | 打开 `metadata.json` |  |  |
| 12 | 打开 Create | 表单和管理列表可见 |  |  |
| 13 | 上传素材 | 上传成功并显示文件 |  |  |
| 14 | 输入 title/prompt/tags 并 Generate | 自动显示任务进度 |  |  |
| 15 | 查看 Agent 日志 | 显示各 Agent 执行记录 |  |  |
| 16 | 等待成功 | 新游戏为 Draft |  |  |
| 17 | Publish | Home 出现新游戏 |  |  |
| 18 | Unpublish | Home 不再出现 |  |  |
| 19 | Delete game | 发布控制列表移除 |  |  |
| 20 | Delete task history | 任务历史移除，产物清理 |  |  |

### 8.2 推荐测试 prompt

```text
生成一个躲避陨石的小游戏，玩家左右移动角色，躲避不断落下的陨石，坚持越久分数越高。使用上传的图片作为展示素材。
```

Title：

```text
Meteor Dodge Lab
```

Tags：

```text
Action, Arcade
```

预期：

- Design Agent 识别为 `arcade-dodger`。
- manifest 中有 `gdd`、`qa`、`storage`、`assets`。
- MinIO 中出现 `games/{task_id}/index.html`、`metadata.json`、`cover.svg`、`assets/*`。
- Publish 后 Home 使用 title 展示游戏名。

## 9. 回归测试策略

### 9.1 每次文档或样式改动

```bash
git diff --check
```

如只改文档，可不跑完整测试，但需要确认链接、章节和交付条件一致。

### 9.2 每次后端逻辑改动

```bash
cd backend
pytest -v
```

必须重点回归：

- auth
- games
- generation
- storage
- assets

### 9.3 每次前端逻辑或样式改动

```bash
cd frontend
npm run build
npm test -- --run
```

涉及 Create、Play、Saved、发布控制时必须手工检查页面。

### 9.4 每次 Docker/MinIO 配置改动

```bash
docker compose up --build
```

检查：

- MinIO bucket 是否创建。
- `minio-init` 是否等待成功。
- 浏览器能否打开 `OBJECT_STORAGE_PUBLIC_BASE_URL` 下对象。

## 10. 缺陷分级

| 等级 | 定义 | 示例 |
| --- | --- | --- |
| P0 | 阻塞核心验收 | 项目无法启动、无法登录、Create 完全不可用、Play 不加载 |
| P1 | 核心功能严重异常 | 生成后无法保存 draft、发布失败、删除误删非本人资源 |
| P2 | 功能可用但体验或边界不足 | 进度显示不够实时、错误提示不精确、部分日志缺 detail |
| P3 | 文案/样式/文档问题 | 字段命名不统一、截图缺失、布局轻微不齐 |

P0/P1 必须提交前修复。P2 视交付时间处理。P3 可记录在后续计划。

## 11. 通过标准

自动测试通过标准：

- 后端 pytest 通过。
- 前端 build 通过。
- 前端组件测试通过。
- E2E 主流程通过，或提供可复现手工验收证据。

手工验收通过标准：

- 登录、Home、Saved、Play、Create、Publish 主流程连续完成。
- 生成后默认 draft。
- 发布后 Home 可见，取消发布后不可见。
- Play 使用对象存储产物 URL。
- MinIO/local 中存在 manifest 和 index.html。
- 删除历史或游戏后关联产物被清理。
- 文档说明完整。

## 12. 测试证据归档

建议归档：

```text
docs/evidence/
  backend-pytest.txt
  frontend-build-test.txt
  docker-compose-start.txt
  generation-task.json
  game-manifest.json
  screenshots/
    home.png
    saved.png
    detail.png
    play.png
    create-task-progress.png
    create-publication-control.png
    minio-object-list.png
```

证据文件可选提交。若不提交截图，应在 README 或验收说明中写明实际测试命令、结果和手工验收结论。
