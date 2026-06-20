# GameWeb MVP 规格说明

最后更新：2026-06-20

## 1. 项目定位

GameWeb 是一个面向课程/项目交付的 AI HTML5 小游戏生成与发布平台。用户可以浏览已发布游戏、查看详情、收藏、游玩，也可以在 Create 页面输入标题、提示词、标签和素材，由后端多 Agent 流程生成可运行的 HTML5 游戏包，保存为草稿后手动发布。

MVP 目标不是构建完整生产级游戏平台，而是证明以下闭环真实可用：

```text
注册/登录
  -> Home 浏览已发布游戏
  -> Detail 收藏/查看信息
  -> Play 通过远程 play_url 加载游戏
  -> Create 创建生成任务
  -> Agent 生成 bundle
  -> 对象存储保存产物
  -> 草稿游戏发布到 Home
```

## 2. 核心交付范围

### 2.1 必须交付

- 邮箱注册、登录、退出和当前用户接口。
- Home 已发布游戏列表，展示标题、作者、简介、标签、封面、游玩次数、收藏状态。
- Saved 收藏列表。
- Detail 游戏详情、点赞、收藏、Play 入口。
- Play 使用后端返回的 `play_url` 在 iframe 中加载远程游戏产物。
- Create 支持标题、prompt、标签、素材上传、生成任务、任务进度、Agent 日志、任务历史。
- Create 中有独立的发布控制列表，支持发布、取消发布、删除游戏、草稿重新生成。
- 生成后默认保存为 `draft`，不自动进入 Home。
- 支持 local 和 MinIO 两种对象存储，Docker Compose 默认使用 MinIO。
- 支持 mock/template 生成和 OpenAI-compatible LLM 生成，DeepSeek 通过 OpenAI-compatible 接口接入。
- 提供 README、系统设计、测试设计、验收标准、实施计划文档。

### 2.2 当前明确不做

- Unity 工程生成。
- 复杂多人在线游戏。
- 生产级审核、计费、推荐和团队协作。
- 真实浏览器运行时 QA。当前 QA Agent 只做静态 HTML 检查。
- 生产级私有对象访问。当前 MinIO bucket 为了本地 Play iframe 可加载，配置为匿名下载。

## 3. 用户角色与关键场景

| 角色 | 目标 | 关键操作 |
| --- | --- | --- |
| 游客 | 浏览和试玩已发布游戏 | Home、搜索、标签筛选、详情、Play |
| 登录用户 | 创建、收藏和发布自己的游戏 | 注册、登录、收藏、Create、发布/取消发布、删除 |
| 游戏作者 | 管理自己生成的草稿和已发布游戏 | 查看 Published games、上传封面、Regenerate、Delete |
| 评审者 | 验证项目交付闭环 | 按 README 启动、查看文档、执行验收步骤 |

## 4. 功能规格

### 4.1 Auth

功能：

- `POST /api/auth/register`：创建本地邮箱账号。
- `POST /api/auth/login`：返回 Bearer JWT。
- `GET /api/auth/me`：根据 Bearer token 返回当前用户。
- `POST /api/auth/logout`：退出接口；前端同时清理 localStorage token。

约束：

- 密码必须哈希保存。
- 注册返回不能包含 `password_hash`。
- 未登录用户不能访问 Create、任务历史、收藏列表、发布控制。

### 4.2 Home

功能：

- 只展示 `status=published` 的游戏。
- 支持按 `q` 搜索标题和简介。
- 支持按标签筛选。
- 游戏卡片展示：封面、标题、作者、简介、标签、游玩次数、点赞/收藏统计、收藏状态。
- Play 按钮跳转 `/play/{game_id}`。
- Saved 按钮进入收藏列表，而不是简单视觉状态。

约束：

- 草稿游戏不能出现在 Home。
- 首页简介来自游戏 `description`，生成游戏时优先从 manifest/GDD 生成，不直接使用用户 prompt 作为简介。

### 4.3 Detail

功能：

- 展示游戏完整信息、作者、标签、统计数据和 Play 入口。
- 登录用户可点赞、收藏，再次点击取消。
- 作者可查看自己的草稿详情。

约束：

- 非作者不能查看 draft 游戏详情。
- 点赞和收藏由唯一约束避免重复记录。

### 4.4 Play

功能：

- 请求 `/api/games/{id}` 获取 `play_url` 和 `manifest_url`。
- 进入页面后调用 `/api/games/{id}/play` 增加游玩次数。
- iframe `src` 必须等于后端返回的 `play_url`。
- 提供 Remote artifact 链接查看 `metadata.json`。
- 提供 Restart 控制重新加载 iframe。

约束：

- Play 不运行前端硬编码游戏组件。
- 生成游戏运行在 iframe sandbox 中。

### 4.5 Create

功能：

- 输入 Title、Prompt、Tags。
- 上传素材，上传后得到 `asset_ids`。
- 点击 Generate 后立即显示 generation task 面板并自动滚动到任务进度。
- 轮询任务详情，展示 status、progress、status_message、Agent 日志、manifest。
- 任务历史与发布控制分开展示，均采用多行排布。
- 已发布/草稿游戏支持 Play、Publish/Unpublish、Delete。
- 草稿游戏支持 Regenerate，重新填充用户最初 prompt。

约束：

- Title 必填，生成后使用 title 作为游戏名，不能使用 prompt 或 “Generated Game” 作为展示名。
- 生成成功后默认 `draft`。
- 删除 task history 时，关联游戏和 MinIO/local 对象产物也应清理。
- 删除 publication control 中的游戏时，也应清理关联对象和关系数据。

### 4.6 Saved

功能：

- 展示当前用户收藏的已发布游戏。
- 收藏列表中的游戏可进入 Detail 或 Play。

约束：

- 未登录访问应跳转登录或得到 401。
- 已取消发布的游戏不应继续出现在收藏列表。

## 5. 生成与 Agent 规格

### 5.1 生成模式

| 配置 | 行为 |
| --- | --- |
| `GENERATION_MODE=template` | 使用本地模板生成稳定 HTML5 游戏 |
| `GENERATION_MODE=multi-agent` | 启用 HTML5 Orchestrator |
| `LLM_PROVIDER=mock` | Programming Agent 使用模板模拟 |
| `LLM_PROVIDER=openai-compatible` | 调用 Chat Completions API |

DeepSeek 使用：

```dotenv
LLM_PROVIDER=openai-compatible
LLM_BASE_URL=https://api.deepseek.com
LLM_MODEL=deepseek-chat
LLM_API_KEY=...
```

### 5.2 多 Agent 职责

| Agent | 职责 | 输出 |
| --- | --- | --- |
| Orchestrator | 调度流程和修复循环 | 任务进度、日志、最终 bundle |
| Asset Agent | 校验素材所有权、复制素材到 bundle | `assets/*` 相对路径和 manifest assets |
| Design Agent | 根据 prompt/title/tags/assets 生成 GDD | `gdd` JSON |
| Programming Agent | 生成单文件 HTML5 游戏 | `index.html` |
| QA Agent | 静态检查 HTML 可玩性和安全规则 | `qa`、`qa_history` |
| Storage Agent | 保存对象并生成 URL | `play_url`、`manifest_url`、`cover_url` |

当前使用自研轻量状态机，不使用 LangGraph/OpenClaw/Hermes/Pi Agent。原因是 MVP 流程固定且短，核心是可验收闭环；引入通用编排框架会增加部署和调试成本。后续如果增加运行时 QA、内容审核、多轮素材理解和复杂分支，可迁移到 LangGraph。

### 5.3 QA 边界

QA Agent 当前只做静态检查：

- HTML 大小限制。
- doctype、html/body 完整性。
- 内联交互脚本。
- score/progress 反馈。
- restart 控制。
- canvas/button 交互表面。
- 禁止外部脚本、外部链接、fetch、WebSocket、远程 URL。

当前不会真实打开浏览器，不会检查 canvas 像素、console error 或布局遮挡。

## 6. 数据规格

| 表 | 用途 |
| --- | --- |
| `users` | 账号、密码哈希、昵称 |
| `games` | 游戏元数据、play_url、manifest_url、发布状态 |
| `tags` | 标签字典 |
| `game_tags` | 游戏标签多对多关系 |
| `generation_tasks` | prompt、title、输入标签、素材、状态、进度、Agent 日志、manifest、结果游戏 |
| `likes` | 点赞记录 |
| `favorites` | 收藏记录 |
| `uploaded_assets` | 上传素材记录、对象 key 和 URL |

版本策略：

- MVP 不单独建 `game_versions` 表。
- 每个 `generation_task.id` 对应一个不可变对象前缀 `games/{task_id}/`。
- 重新生成创建新任务和新草稿游戏，不覆盖旧产物。
- manifest 中保留 `version.number` 和 `remix_of` 扩展位。

## 7. 产物与存储规格

生成产物以 bundle 形式保存：

```text
games/{task_id}/
  index.html
  metadata.json
  cover.svg
  assets/
    uploaded-file.png
```

对象存储：

- local：写入 `STORAGE_ROOT/{bucket}/{key}`，通过 `/assets/{bucket}/{key}` 访问。
- MinIO：写入 bucket `gameweb`，浏览器通过 `OBJECT_STORAGE_PUBLIC_BASE_URL/{key}` 访问。

Play 消费协议：

- 后端返回 `play_url`。
- 前端 iframe 只使用 `play_url`。
- `index.html` 中引用素材必须使用相对路径 `assets/...`。

## 8. 配置规格

后端配置只由 `backend/.env` 或真实环境变量读取，前端不读取后端 `.env`。

必要配置：

- `DATABASE_URL`
- `JWT_SECRET`
- `FRONTEND_ORIGIN`
- `OBJECT_STORAGE_PROVIDER`
- `OBJECT_STORAGE_BUCKET`
- `LLM_PROVIDER`

MinIO 配置：

- `OBJECT_STORAGE_ENDPOINT_URL`
- `OBJECT_STORAGE_PUBLIC_BASE_URL`
- `OBJECT_STORAGE_ACCESS_KEY_ID`
- `OBJECT_STORAGE_SECRET_ACCESS_KEY`

LLM 配置：

- `LLM_BASE_URL`
- `LLM_MODEL`
- `LLM_API_KEY`

## 9. 安全规格

- Bearer JWT 保护受限 API。
- 发布、取消发布、删除必须校验作者。
- 任务查询/删除/重试必须校验任务所有者。
- 上传素材必须校验用户所有权。
- 上传文件限制 MIME 类型和大小。
- 生成游戏 iframe sandbox 运行。
- LLM key 和 MinIO key 只在后端环境变量中。
- QA 静态检查默认禁止外部网络和外部脚本。

已知安全边界：

- localStorage token 有 XSS 泄露风险，生产建议改 HttpOnly Cookie 或短 token。
- MinIO 匿名下载便于本地演示，但不适合私有草稿生产场景。
- SVG 上传有主动内容风险，生产建议禁用或净化。

## 10. 验收标准

MVP 通过标准：

- 注册、登录、退出可用。
- Home 至少展示已有发布游戏。
- 收藏功能有真实 Saved 列表。
- Play iframe 使用后端 `play_url`。
- Create 能创建任务并展示 Agent 执行记录。
- 生成结果默认 draft，可手动 publish。
- Publish 后 Home 可见，Unpublish 后 Home 不可见。
- 删除任务历史和删除游戏能清理关联数据和对象产物。
- Docker Compose 能启动 frontend、backend、MinIO。
- 文档说明架构、数据、Agent、产物协议、安全、失败恢复、可观测性。

## 11. 后续演进

- PostgreSQL + Alembic 替代 SQLite create_all/兼容迁移。
- 持久化队列替代进程内线程池。
- Playwright runtime QA 验证生成游戏真实运行。
- 私有 bucket + 签名 URL 保护草稿资源。
- 更完整的 Agent 编排框架和审计日志。
- 内容审核、举报、版本回滚和 Remix。
