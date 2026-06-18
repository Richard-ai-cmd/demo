# GameWeb MVP 测试设计文档

## 1. 测试目标

本测试设计用于验证 GameWeb MVP 是否满足课程/项目交付要求。测试重点是核心业务闭环，而不是覆盖所有生产级边界。

核心闭环：

```text
注册/登录 -> Home 浏览游戏 -> Detail 查看详情 -> Play 运行游戏
                         -> Create 输入创意 -> Agent 生成 -> 发布到 Home -> Play 新游戏
```

测试目标：

- 验证认证、游戏浏览、游戏运行、生成发布等核心功能可用。
- 验证 Play 页面加载的是后端返回的产物 URL。
- 验证 Create 会生成任务、文件、游戏元数据和可运行产物。
- 验证测试数据和交付文档能支撑人工验收。

## 2. 测试范围

### 2.1 范围内

- 用户注册、登录、退出、当前用户。
- 登录保护。
- 游戏列表、搜索、标签筛选、详情。
- 点赞、收藏、游玩次数。
- 本地对象存储路径和静态资源访问。
- 模板 Agent 生成点击类、躲避类、问答类游戏。
- 生成任务状态、进度、日志和结果。
- 前端 Home、Detail、Play、Create 页面基础交互。
- 端到端主流程。
- README 启动命令和测试数据。

### 2.2 范围外

- 第三方 OAuth 真实授权流程。
- 真实 LLM 生成质量评估。
- 云对象存储兼容性。
- 高并发压测。
- 多浏览器深度兼容测试。
- 生产级安全渗透测试。

## 3. 测试类型

| 类型 | 工具 | 目标 |
| --- | --- | --- |
| 后端单元测试 | pytest | 验证服务函数、模板 Agent、模型行为 |
| 后端接口测试 | pytest + FastAPI TestClient | 验证 REST API 输入输出和状态码 |
| 前端组件测试 | Vitest + Testing Library | 验证页面渲染和基础交互 |
| 端到端测试 | Playwright | 验证用户主流程 |
| 手工验收测试 | 浏览器 + 数据库/文件检查 | 验证交付演示效果和证据 |

## 4. 测试环境

### 4.1 本地开发环境

- Python 3.11+
- Node.js 20+
- Docker Desktop
- Chromium 或 Chrome

### 4.2 环境变量

测试环境使用独立配置：

```bash
DATABASE_URL=sqlite:///:memory:
JWT_SECRET=test-secret
STORAGE_ROOT=<temporary-directory>
PUBLIC_ASSET_BASE_URL=http://testserver/assets
FRONTEND_ORIGIN=http://localhost:5173
LLM_PROVIDER=mock
```

### 4.3 测试数据

自动测试使用测试用例内创建的数据，避免依赖开发数据库。

手工验收使用种子数据：

- 用户：`demo@example.com`
- 密码：`demo123456`
- 游戏：
  - Star Clicker
  - Meteor Dodge
  - Knowledge Quiz
- 标签：
  - Arcade
  - Puzzle
  - Quiz
  - Action
  - Casual

## 5. 后端测试设计

### 5.1 测试文件结构

```text
backend/tests/
  conftest.py
  test_health.py
  test_models.py
  test_auth.py
  test_games.py
  test_generation.py
  test_storage.py
```

### 5.2 通用测试夹具

`conftest.py` 提供：

- 临时 SQLite 数据库。
- 临时 storage 目录。
- FastAPI TestClient。
- 每个测试前重建表结构。

通过标准：

- 测试之间没有数据污染。
- 不依赖真实 `.env`。
- 不写入生产 storage 目录。

### 5.3 Health 测试

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-HEALTH-001 | 健康检查 | `GET /api/health` | 200，返回 `{"status":"ok"}` |

### 5.4 Auth 测试

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-AUTH-001 | 注册成功 | 新邮箱、密码、昵称 | 201，返回用户信息 |
| BE-AUTH-002 | 重复注册 | 已存在邮箱 | 409 |
| BE-AUTH-003 | 登录成功 | 正确邮箱密码 | 200，返回 access token |
| BE-AUTH-004 | 登录失败 | 错误密码 | 401 |
| BE-AUTH-005 | 当前用户 | Bearer token | 200，返回当前用户 |
| BE-AUTH-006 | 无 token 访问当前用户 | 无 Authorization | 401 |
| BE-AUTH-007 | 退出登录 | `POST /api/auth/logout` | 200，返回 logged out |

关键断言：

- 注册后密码字段不返回给前端。
- 数据库中的密码不是明文。
- 无效 token 不允许访问受保护接口。

### 5.5 Game 测试

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-GAME-001 | 获取游戏列表 | `GET /api/games` | 200，返回 items |
| BE-GAME-002 | 搜索游戏 | `GET /api/games?q=click` | 只返回匹配标题或简介的游戏 |
| BE-GAME-003 | 标签筛选 | `GET /api/games?tag=Arcade` | 只返回包含 Arcade 标签的游戏 |
| BE-GAME-004 | 获取详情 | `GET /api/games/{id}` | 200，返回详情和 play_url |
| BE-GAME-005 | 不存在详情 | 错误 game_id | 404 |
| BE-GAME-006 | 游玩次数自增 | `POST /api/games/{id}/play` | play_count +1 |
| BE-GAME-007 | 点赞切换 | 登录后点赞两次 | 第一次增加，第二次取消 |
| BE-GAME-008 | 收藏切换 | 登录后收藏两次 | 第一次增加，第二次取消 |

关键断言：

- `play_url`、`manifest_url`、`cover_url` 都来自后端数据。
- 未发布游戏不出现在 Home 列表。
- 点赞和收藏不会产生重复记录。

### 5.6 Storage 测试

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-STORAGE-001 | 生成目录 | game_id | 创建 `storage/games/{game_id}` |
| BE-STORAGE-002 | 写入入口文件 | title、prompt | 生成 `index.html` |
| BE-STORAGE-003 | 写入元数据 | tags、template | 生成 `metadata.json` |
| BE-STORAGE-004 | 写入封面 | game_id | 生成 `cover.png` |
| BE-STORAGE-005 | 防目录穿越 | 包含 `../` 的 game_id | 拒绝或规范化到安全路径 |

关键断言：

- 所有文件只写入 `storage/games/{game_id}`。
- 返回 URL 和实际文件路径对应。

### 5.7 Agent 测试

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-AGENT-001 | 点击模板 | prompt 包含 click 或默认 | 选择 clicker 模板 |
| BE-AGENT-002 | 躲避模板 | prompt 包含 dodge/meteor/躲避 | 选择 dodger 模板 |
| BE-AGENT-003 | 问答模板 | prompt 包含 quiz/问答/知识 | 选择 quiz 模板 |
| BE-AGENT-004 | 生成结果 | title、prompt、tags | 产物文件完整，返回 URL |

关键断言：

- 模板选择可预测。
- 生成的 HTML 包含标题和可交互脚本。
- metadata 包含 id、title、template、tags。

### 5.8 Generation 测试

| 用例 ID | 用例 | 输入 | 期望 |
| --- | --- | --- | --- |
| BE-GEN-001 | 未登录创建任务 | 无 token | 401 |
| BE-GEN-002 | 创建任务成功 | prompt、title、tags | 201，status=succeeded，progress=100 |
| BE-GEN-003 | 创建游戏记录 | 成功任务 | games 表新增记录 |
| BE-GEN-004 | 结果关联 | 成功任务 | `result_game_id` 指向新游戏 |
| BE-GEN-005 | 查看任务 | task_id | 返回状态、日志、结果 |
| BE-GEN-006 | 失败任务 | 模拟生成异常 | status=failed，error_message 有值 |
| BE-GEN-007 | 重试任务 | failed task | 创建或更新任务并重新生成 |

关键断言：

- 任务状态只能是 `pending`、`running`、`succeeded`、`failed`。
- 成功任务必须有产物文件。
- 成功任务必须发布到 Home。

## 6. 前端测试设计

### 6.1 测试文件结构

```text
frontend/src/tests/
  auth.test.tsx
  home.test.tsx
  create.test.tsx
frontend/e2e/
  mvp-flow.spec.ts
```

### 6.2 Auth 页面测试

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-AUTH-001 | 登录表单渲染 | 打开 LoginPage | 显示邮箱、密码、登录按钮 |
| FE-AUTH-002 | 登录成功 | mock API 返回 token | token 存入 localStorage，跳转 Home |
| FE-AUTH-003 | 登录失败 | mock API 返回错误 | 显示错误提示 |
| FE-AUTH-004 | 注册表单渲染 | 打开 RegisterPage | 显示邮箱、密码、昵称、注册按钮 |
| FE-AUTH-005 | 注册成功 | mock API 成功 | 跳转 Login |

### 6.3 Home 页面测试

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-HOME-001 | 列表渲染 | mock 3 个游戏 | 页面显示 3 张游戏卡片 |
| FE-HOME-002 | 搜索 | 输入关键词 | 调用 `/api/games?q=关键词` |
| FE-HOME-003 | 标签筛选 | 点击标签 | 调用 `/api/games?tag=标签` |
| FE-HOME-004 | Play 链接 | 点击 Play | 导航到 `/play/{id}` |
| FE-HOME-005 | 详情链接 | 点击详情 | 导航到 `/games/{id}` |

### 6.4 Detail 页面测试

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-DETAIL-001 | 详情渲染 | mock 游戏详情 | 显示标题、简介、标签、统计数据 |
| FE-DETAIL-002 | Play 按钮 | 点击 Play | 导航到 `/play/{id}` |
| FE-DETAIL-003 | 加载失败 | API 404 | 显示错误或返回入口 |

### 6.5 Play 页面测试

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-PLAY-001 | 加载详情 | 打开 `/play/{id}` | 请求游戏详情 |
| FE-PLAY-002 | 记录游玩 | 页面加载后 | 调用 `POST /api/games/{id}/play` |
| FE-PLAY-003 | iframe src | API 返回 play_url | iframe src 等于 play_url |
| FE-PLAY-004 | sandbox | 渲染 iframe | iframe 包含 sandbox 属性 |

### 6.6 Create 页面测试

| 用例 ID | 用例 | 操作 | 期望 |
| --- | --- | --- | --- |
| FE-CREATE-001 | 表单渲染 | 打开 CreatePage | 显示 prompt、title、tags、提交按钮 |
| FE-CREATE-002 | 空 prompt | 直接提交 | 阻止提交或显示错误 |
| FE-CREATE-003 | 创建成功 | mock task succeeded | 显示进度 100、日志、Play 链接 |
| FE-CREATE-004 | 创建失败 | mock task failed | 显示失败原因和重试入口 |

## 7. 端到端测试设计

### 7.1 E2E 前置条件

- 后端已启动。
- 前端已启动。
- 已执行 seed 脚本。
- 测试账号可登录。

### 7.2 E2E 用例

| 用例 ID | 用例 | 步骤 | 期望 |
| --- | --- | --- | --- |
| E2E-001 | 首页可访问 | 打开 `/` | 显示 GameWeb 和游戏列表 |
| E2E-002 | 登录流程 | 打开登录页，输入测试账号 | 登录成功，回到 Home |
| E2E-003 | 游戏浏览 | 搜索并点击详情 | 详情页显示正确游戏 |
| E2E-004 | 游戏运行 | 点击 Play | iframe 加载 play_url |
| E2E-005 | 生成发布 | 进入 Create，提交创意 | 任务成功，新游戏可 Play |

### 7.3 E2E 关键断言

- `page.locator("iframe").getAttribute("src")` 包含 `/assets/games/`。
- Create 成功后页面显示 `succeeded` 或成功结果。
- Home 重新加载后能找到新游戏标题。

## 8. 手工验收测试设计

### 8.1 手工验收记录表

| 序号 | 步骤 | 预期结果 | 实际结果 | 结论 |
| --- | --- | --- | --- | --- |
| 1 | 按 README 启动项目 | 前端和后端均可访问 |  |  |
| 2 | 使用测试账号登录 | 登录成功 |  |  |
| 3 | 打开 Home | 至少 3 个游戏 |  |  |
| 4 | 搜索关键词 | 列表过滤 |  |  |
| 5 | 点击标签 | 标签筛选生效 |  |  |
| 6 | 打开详情页 | 展示游戏详情 |  |  |
| 7 | 点赞收藏 | 状态变化 |  |  |
| 8 | 点击 Play | 游戏可运行 |  |  |
| 9 | 检查 iframe src | 来自 `play_url` |  |  |
| 10 | 打开 Create | 表单可用 |  |  |
| 11 | 输入创意并提交 | 任务开始 |  |  |
| 12 | 等待生成成功 | 状态 succeeded |  |  |
| 13 | 查看 storage 目录 | 产物文件存在 |  |  |
| 14 | 回到 Home | 新游戏出现 |  |  |
| 15 | Play 新游戏 | 新游戏可交互 |  |  |

### 8.2 手工测试数据

推荐创意：

```text
生成一个躲避陨石的小游戏，玩家左右移动角色，躲避不断落下的陨石，坚持越久分数越高。
```

推荐标签：

```text
Action, Arcade
```

预期结果：

- Agent 选择 dodger 模板。
- 生成目录类似 `storage/games/{task_id}/`。
- `metadata.json` 中 template 为 `dodger`。
- Play 页面可看到 canvas 或可交互区域。

## 9. 回归测试策略

每次修改后至少运行：

```bash
cd backend
pytest -v
```

```bash
cd frontend
npm run build
npm test
```

涉及跨页面流程时额外运行：

```bash
cd frontend
npm run e2e
```

必须手工回归的场景：

- 修改认证逻辑。
- 修改游戏列表或详情 API。
- 修改 Play 页面。
- 修改 Agent 或 storage 逻辑。
- 修改 Create 任务流程。

## 10. 缺陷分级

| 等级 | 定义 | 示例 |
| --- | --- | --- |
| P0 | 阻塞验收核心流程 | 项目无法启动、无法登录、Create 完全不可用 |
| P1 | 核心功能部分失败 | Play 不加载 play_url、生成后 Home 不显示 |
| P2 | 非核心功能异常 | 点赞数量显示延迟、错误提示不清晰 |
| P3 | 体验或文案问题 | 样式不整齐、文案不统一 |

P0 和 P1 必须在提交前修复。P2 可以视时间修复。P3 不阻塞 MVP，但应记录在完成度说明中。

## 11. 通过标准

自动测试通过标准：

- 后端 pytest 全部通过。
- 前端 build 成功。
- 前端组件测试通过。
- E2E 主流程通过或提供可复现的手工验收证据。

手工验收通过标准：

- 登录、Home、Play、Create 主流程连续完成。
- 至少 3 个游戏可见。
- 至少 1 个游戏由 Create 生成。
- Play 使用产物 URL。
- storage 目录中存在生成产物。
- 文档和启动命令完整。

## 12. 测试证据归档

建议将测试证据放入：

```text
docs/evidence/
  backend-pytest.txt
  frontend-build.txt
  e2e-result.txt
  screenshots/
    home.png
    play.png
    create-success.png
    storage-files.png
```

证据文件可选提交。如果不提交截图，应在 README 或完成度说明中写明测试命令输出和手工验收结果。
