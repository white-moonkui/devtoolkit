# AI质量审核平台 v2.0 重建计划

> 基于用户提供的UI设计规范，完全重建前端（Tailwind CSS v4），后端API同步设计
>
> 更新日期：2026-04-16 | 版本：v2.1

---

## TL;DR

**目标**：使用Tailwind CSS v4完全重建前端，替换Ant Design；后端API同步重构支持AI对话功能

**技术决策更新**：
- Tailwind v4（Rust引擎，构建快5倍）
- Zustand + persist（状态持久化）
- SSE流式响应（AI对话）
- 渐进式迁移（保留antd，逐步替换）

**交付物**：
- Tailwind v4配置 + 全局样式
- 6个页面（5个重构 + 1个新增AI审核页）
- 多用户侧边栏
- Zustand状态管理（持久化）
- FastAPI后端API（SSE流式响应）

**工期**：约7天（按阶段执行）

---

## Context

### 原始需求
用户上传了一份详细的UI设计方案，包含：
- 深色科技风格（#0a192f主背景 + 渐变蓝强调色）
- 5个核心页面（知识库、AI审核、审核执行、不符合项管理、管理员汇总）
- Tailwind CSS组件规范
- 状态驱动流程
- 多用户支持

### 技术决策
- **前端**：React + Tailwind CSS v4（@tailwindcss/vite插件）
- **后端**：FastAPI + LangChain/OpenAI（支持SSE流式响应）
- **状态**：Zustand + persist中间件（状态持久化）
- **图标**：Feather Icons（替换Ant Design Icons）
- **迁移策略**：渐进式迁移（保留antd，逐步替换核心组件）

---

## Work Objectives

### 核心目标
1. 使用Tailwind CSS重建前端UI
2. 实现用户提供的5个页面设计
3. 新增AI辅助审核对话功能
4. 重构后端API支持新功能
5. 实现多用户角色支持
6. **保留现有启动器**（启动.bat + 清理项目.bat）

### Must Have (必须保留)
- `启动.bat` - 8个菜单项全部保留：启动服务、安装依赖、devtoolkit check等
- `清理项目.bat` - 交付前清理功能
- DevToolkit集成 - 工作流命令 `python devtoolkit/__main__.py check`

### 具体交付

| 交付物 | 说明 |
|--------|------|
| `vite.config.ts` | 添加@tailwindcss/vite插件（v4） |
| `index.css` | 全局样式、CSS变量、@theme配置（v4） |
| `Layout.tsx` | 多用户侧边栏布局 |
| `StatusBadge.tsx` | 状态标签组件（页面共享） |
| `KnowledgeBase.tsx` | 知识库管理页 |
| `AIAudit.tsx` | AI辅助审核页（新增，SSE） |
| `AuditExecution.tsx` | 审核执行页 |
| `Nonconformity.tsx` | 不符合项管理页 |
| `AdminDashboard.tsx` | 管理员汇总页 |
| `HomePage.tsx` | 首页仪表盘（重构） |
| `stores/*.ts` | Zustand状态管理（含persist持久化） |
| API Routes | 后端API重构（含SSE流式响应） |

---

## Verification Strategy

### QA Policy
每个任务完成后，Agent执行QA验证：
- UI组件在浏览器中正确渲染
- 页面间路由正常工作
- 状态更新正确反映在UI

### 测试命令
```bash
# 前端开发
cd frontend && npm run dev

# 后端开发
cd backend && uvicorn app.main:app --reload

# 构建测试
cd frontend && npm run build
```

---

## Execution Strategy

### Phase 1: 基础架构
```
T1 → T2 → T3 → T4 (串行)
```

| Task | What | Agent |
|------|------|-------|
| T1 | 移除Ant Design依赖，安装配置Tailwind v4 | frontend |
| T2 | 创建全局CSS变量和@theme配置（v4） | frontend |
| T3 | 引入Feather Icons，创建Icon组件 | frontend |
| T4 | 重构Layout组件（侧边栏+多用户+StatusBadge） | frontend |

### Phase 2: 页面重建（串行）
```
T5 → T6 → T7 → T8 → T9 → T10
```

| Task | What | Agent |
|------|------|-------|
| T5 | 首页仪表盘（统计卡片+快捷入口） | frontend |
| T6 | 知识库管理页（拖拽上传+文档网格） | frontend |
| T7 | AI辅助审核页（对话UI+消息气泡） | frontend |
| T8 | 审核执行页（要素清单+资料表格） | frontend |
| T9 | 不符合项管理页（状态卡片+证据提交） | frontend |
| T10 | 管理员汇总页（数据看板+任务表格） | frontend |

### Phase 3: 状态管理与API
```
T11 → T12 → T13
```

| Task | What | Agent |
|------|------|-------|
| T11 | Zustand状态管理（auditStore, knowledgeStore） | frontend |
| T12 | 后端API重构（auth, knowledge, audit, ai路由） | backend |
| T13 | 前后端联调 + AI对话功能集成 | fullstack |

### Phase 4: 收尾
```
T14 → T15
```

| Task | What | Agent |
|------|------|-------|
| T14 | 响应式设计优化 + 动效完善 | frontend |
| T15 | 端到端测试 + 文档更新 | QA |

---

## TODOs

### Phase 1: 基础架构

- [ ] 1. **配置Tailwind v4（替代Ant Design）**

  **What to do**:
  - **渐进式迁移**：先保留antd，逐步替换核心组件
  - 安装 Tailwind v4: `npm install tailwindcss@latest @tailwindcss/vite`
  - 在 `vite.config.ts` 添加 `@tailwindcss/vite` 插件
  - **不需要** `tailwind.config.js`（v4使用CSS配置）
  - 保留antd依赖，但不再新增使用

  **References**:
  - `frontend/package.json` - 当前依赖
  - `frontend/vite.config.ts` - Vite配置
  - Tailwind v4文档: https://tailwindcss.com/docs/upgrade-guide

  **QA Scenarios**:
  ```
  场景: Tailwind v4正确配置
  工具: Bash
  步骤:
    1. cd frontend && npm run build
    2. 检查build是否成功，无Tailwind错误
  预期: 构建成功，输出包含处理后的Tailwind类
  ```

- [ ] 2. **创建全局CSS变量和@theme配置（v4）**

  **What to do**:
  - 重写 `src/index.css` 替换Ant Design变量
  - 使用v4的 `@import "tailwindcss"` 替代 `@tailwind` 指令
  - 使用 `@theme` 块定义自定义颜色和渐变：
    ```css
    @theme {
      --color-primary: #0a192f;
      --color-card: #1e293b;
      --color-accent: #00b4d8;
      --color-accent-light: #00c9ff;
      --color-success: #00c9ff;
      --color-error: #ff4d4f;
      --color-warning: #ffd54f;
    }
    ```
  - 定义CSS变量: `--bg-primary`, `--bg-card`, `--accent-primary`
  - 添加背景网格纹理
  - 定义全局过渡动画
  - 添加自定义滚动条样式

  **References**:
  - 用户方案: CSS Variables定义
  - `frontend/src/index.css` - 当前样式
  - Tailwind v4 @theme文档

  **QA Scenarios**:
  ```
  场景: 全局样式正确应用
  工具: Playwright
  步骤:
    1. 启动开发服务器 npm run dev
    2. 打开 http://localhost:5173
    3. 验证body背景为 #0a192f
    4. 验证背景有网格纹理
  预期: 样式与设计规范一致
  ```

- [ ] 3. **引入Feather Icons，创建Icon组件**

  **What to do**:
  - 安装: `npm install react-feather` 或使用 SVG 直接引入
  - 创建 `src/components/icons/index.ts` 统一导出
  - 替换Layout.tsx中所有Ant Design Icons为Feather Icons
  - 确保图标尺寸统一（16px/20px/24px）

  **References**:
  - 用户方案: Feather Icons规范
  - `frontend/src/components/Layout.tsx` - 当前Icons使用

  **QA Scenarios**:
  ```
  场景: 图标正确显示
  工具: Playwright
  步骤:
    1. 启动前端 npm run dev
    2. 检查侧边栏图标是否显示
    3. 验证图标为线性风格，非填充风格
  预期: 所有图标为Feather线性风格
  ```

- [ ] 4. **重构Layout组件（多用户侧边栏+ErrorBoundary）**

  **What to do**:
  - 使用Tailwind重写Layout.tsx
  - 实现固定左侧边栏（w-64, bg-primary）
  - 导航菜单使用 `flex items-center px-4 py-3 rounded-xl`
  - 当前页面高亮显示（bg-accent/20, text-accent）
  - 底部用户信息区域
  - 支持 Auditor / Admin 两种角色显示不同菜单
  - **创建ErrorBoundary组件**：防止单点故障导致白屏（遵循CLAUDE.md规范）
    ```tsx
    // src/components/ErrorBoundary.tsx
    class ErrorBoundary extends React.Component {
      state = { hasError: false, error: null };
      static getDerivedStateFromError(error) {
        return { hasError: true, error };
      }
      componentDidCatch(error, errorInfo) {
        console.error('Error caught:', error, errorInfo);
      }
      render() {
        if (this.state.hasError) {
          return <div className="p-4">出了点问题，请刷新页面</div>;
        }
        return this.props.children;
      }
    }
    ```

  **Must NOT**:
  - 不使用Ant Design Layout组件
  - 不使用Ant Design Menu组件

  **References**:
  - 用户方案: 侧边栏HTML结构
  - `frontend/src/components/Layout.tsx` - 当前实现
  - CLAUDE.md: 防止生产环境白屏，单点故障不影响整体

  **QA Scenarios**:
  ```
  场景: 侧边栏正确渲染
  工具: Playwright
  步骤:
    1. 打开首页
    2. 验证左侧240px固定侧边栏
    3. 验证Logo显示
    4. 验证导航菜单项
    5. 验证底部用户信息
  预期: 侧边栏与设计一致
  ```

### Phase 2: 页面重建

- [ ] 5. **首页仪表盘（统计卡片+快捷入口）**

  **What to do**:
  - 创建 `src/pages/HomePage.tsx`
  - 4个统计卡片（审核任务、符合项、待处理、不符合项）
  - 卡片使用渐变背景 `bg-gradient-to-br from-blue-900 to-blue-800`
  - 快捷操作入口（创建审核、查看知识库、AI辅助）
  - 最近活动记录列表

  **References**:
  - 用户方案: 管理员汇总页统计卡片
  - `frontend/src/pages/HomePage.tsx` - 当前实现

  **QA Scenarios**:
  ```
  场景: 首页统计卡片显示
  工具: Playwright
  步骤:
    1. 打开 /
    2. 验证4个统计卡片
    3. 验证卡片渐变背景
    4. 验证数字和标签显示
  预期: 统计卡片正确渲染
  ```

- [ ] 6. **知识库管理页（拖拽上传+文档网格）**

  **What to do**:
  - 创建 `src/pages/KnowledgeBase.tsx`
  - 拖拽上传区（border-dashed border-2 border-gray-700）
  - 上传区悬停边框变蓝 `hover:border-accent`
  - 文档卡片网格 `grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6`
  - 文档卡片显示文件名、类型、日期、标签
  - 支持PDF/DOCX/Excel图标区分

  **References**:
  - 用户方案: 知识库管理页HTML

  **QA Scenarios**:
  ```
  场景: 知识库页面上传功能
  工具: Playwright
  步骤:
    1. 打开 /knowledge
    2. 验证拖拽上传区
    3. 验证上传区边框虚线样式
    4. 验证悬停效果
  预期: 上传区UI正确
  ```

- [ ] 7. **AI辅助审核页（对话UI+消息气泡）**

  **What to do**:
  - 创建 `src/pages/AIAudit.tsx`（新增页面）
  - AI对话容器 `card h-[600px] flex flex-col`
  - 消息列表区域 `flex-1 overflow-y-auto`
  - AI消息气泡（左侧蓝色圆形头像）
  - 用户消息气泡（右侧对齐）
  - 底部输入区 `border-t border-gray-800`
  - 输入框 `bg-[#1e293b] border border-gray-700 rounded-xl`
  - 发送按钮 `button-primary w-12 h-12`

  **References**:
  - 用户方案: AI辅助审核页HTML

  **QA Scenarios**:
  ```
  场景: AI对话页面显示
  工具: Playwright
  步骤:
    1. 打开 /audit
    2. 验证对话容器高度600px
    3. 验证AI消息左侧气泡
    4. 验证用户消息右侧气泡
    5. 验证输入框和发送按钮
  预期: 对话界面正确渲染
  ```

- [ ] 8. **审核执行页（要素清单+资料表格）**

  **What to do**:
  - 创建 `src/pages/AuditExecution.tsx`
  - 推荐审核要素卡片 `card p-4 bg-[#1e293b]`
  - 要素卡片显示条款号、描述、必审标记
  - 资料清单表格 `table w-full`
  - 表格行悬停效果 `hover:bg-[#1e293b]`
  - 状态标签组件 `<StatusBadge status={...} />`

  **References**:
  - 用户方案: 审核执行页HTML

  **QA Scenarios**:
  ```
  场景: 审核执行页表格
  工具: Playwright
  步骤:
    1. 打开 /audit/execution
    2. 验证审核要素卡片
    3. 验证资料清单表格
    4. 验证状态标签颜色
  预期: 表格和状态正确显示
  ```

- [ ] 9. **不符合项管理页（状态卡片+证据提交）**

  **What to do**:
  - 创建 `src/pages/Nonconformity.tsx`
  - 不符合项卡片列表
  - 卡片头部显示编号和状态标签
  - 审核发现区域 `bg-gray-800 rounded-lg p-3`
  - 证据显示 `bg-blue-900 text-blue-300 px-2 py-1 rounded`
  - 二次提交证据按钮
  - 确认按钮（提交后显示）`bg-green-900 text-green-300 rounded-lg`

  **References**:
  - 用户方案: 不符合项管理页HTML

  **QA Scenarios**:
  ```
  场景: 不符合项页面状态流转
  工具: Playwright
  步骤:
    1. 打开 /audit/nonconformity
    2. 验证不符合项卡片列表
    3. 验证红色状态标签
    4. 验证证据提交按钮
  预期: 页面正确渲染
  ```

- [ ] 10. **管理员汇总页（数据看板+任务表格）**

  **What to do**:
  - 创建 `src/pages/AdminDashboard.tsx`
  - 4个渐变统计卡片 `bg-gradient-to-br from-blue-900 to-blue-800`
  - 审核任务列表表格
  - 表格显示单位、类型、状态、时间
  - 操作列添加按钮
  - 状态标签自动匹配颜色

  **References**:
  - 用户方案: 管理员汇总页HTML

  **QA Scenarios**:
  ```
  场景: 管理员页面统计和表格
  工具: Playwright
  步骤:
    1. 打开 /admin
    2. 验证4个渐变统计卡片
    3. 验证任务列表表格
    4. 验证状态标签
  预期: 数据看板正确显示
  ```

### Phase 3: 状态管理与API

- [ ] 11. **Zustand状态管理（含持久化）**

  **What to do**:
  - 安装persist: `npm install zustand`
  - 创建 `src/stores/auditStore.ts`（含persist）
    - currentAudit, auditTasks, nonconformities, documentChecklist
  - 创建 `src/stores/knowledgeStore.ts`（含persist）
    - documents, categories, uploadProgress
  - 创建 `src/stores/chatStore.ts`（含persist）
    - messages, sessionId, isLoading
  - 创建 `src/stores/userStore.ts`（含persist）
    - user, userRole, permissions
  - 创建 `src/components/StatusBadge.tsx`
    - 自动匹配状态颜色
  - 使用zustand persist中间件实现状态持久化：
    ```typescript
    create<StoreState>()(
      persist(
        (set) => ({ ... }),
        { name: 'audit-store' }
      )
    )
    ```

  **References**:
  - `frontend/src/stores/` - 当前store结构
  - zustand persist文档

  **QA Scenarios**:
  ```
  场景: 状态管理正常工作
  工具: Playwright + Bash
  步骤:
    1. 启动前端开发服务器
    2. 导航到不同页面
    3. 检查Zustand状态变化
  预期: 状态正确更新
  ```

- [ ] 12. **后端API重构（含SSE流式响应）**

  **What to do**:
  - 重构路由结构:
    - `/api/v1/auth/` - 认证
    - `/api/v1/knowledge/` - 知识库
    - `/api/v1/audit/` - 审核任务
    - `/api/v1/ai/` - AI对话
    - `/api/v1/reports/` - 报告
  - 实现核心API:
    - `POST /auth/login` - 登录
    - `POST /knowledge/upload` - 上传文档
    - `GET /knowledge` - 获取文档列表
    - `POST /audit` - 创建审核
    - `PUT /audit/{id}/nonconformity` - 更新不符合项
    - `POST /ai/chat` - AI对话（同步）
    - `POST /ai/chat/stream` - **AI对话SSE流式响应（新增）**
  - 创建数据模型
  - 实现文档解析（pdfplumber, python-docx）
  - 集成AI服务（LangChain + OpenAI）
  - 实现SSE流式响应：
    ```python
    from fastapi import FastAPI
    from fastapi.responses import StreamingResponse

    @app.post("/ai/chat/stream")
    async def chat_stream(request: ChatRequest):
        async def generate():
            for chunk in ai_stream(request.message):
                yield f"data: {json.dumps(chunk)}\n\n"
        return StreamingResponse(generate(), media_type="text/event-stream")
    ```

  **References**:
  - `backend/app/` - 当前后端结构
  - `backend/requirements.txt` - 当前依赖
  - FastAPI SSE文档

  **QA Scenarios**:
  ```
  场景: 后端API正常工作
  工具: Bash (curl)
  步骤:
    1. 启动后端 uvicorn
    2. 测试登录API
    3. 测试知识库上传
  预期: API返回正确响应
  ```

- [ ] 13. **前后端联调 + AI对话功能**

  **What to do**:
  - 连接前端zustand store到后端API
  - 实现AI对话流（发送消息 → 流式响应 → 保存历史）
  - 实现文件上传进度显示
  - 实现状态自动更新

  **References**:
  - `frontend/src/api/` - API客户端
  - `backend/app/routers/` - API路由

  **QA Scenarios**:
  ```
  场景: AI对话功能完整流程
  工具: Playwright
  步骤:
    1. 登录系统
    2. 进入AI审核页面
    3. 发送消息 "生成审核计划"
    4. 验证AI回复显示
    5. 验证消息保存到历史
  预期: AI对话完整可用
  ```

### Phase 4: 收尾

- [ ] 14. **响应式设计优化 + 动效完善**

  **What to do**:
  - 验证移动端布局（< 768px）
  - 侧边栏在移动端可折叠
  - 按钮悬停动效 `hover:scale-105 hover:shadow-lg`
  - 卡片悬停动效 `hover:shadow-3xl`
  - 页面切换过渡动画

  **References**:
  - Tailwind响应式断点文档

  **QA Scenarios**:
  ```
  场景: 响应式和动效
  工具: Playwright
  步骤:
    1. 调整浏览器宽度 < 768px
    2. 验证侧边栏折叠
    3. 悬停按钮验证scale效果
    4. 悬停卡片验证阴影增强
  预期: 响应式和动效正确
  ```

- [ ] 15. **端到端测试 + 文档更新 + 启动器保留**

  **What to do**:
  - 创建Playwright E2E测试
  - 更新README.md
  - 更新WORKFLOW.md
  - **保留启动.bat**：确保所有功能菜单项正常工作
    - [1] 启动所有服务
    - [2] 只启动后端
    - [3] 只启动前端
    - [4] 安装后端依赖
    - [5] 安装前端依赖
    - [6] devtoolkit check
    - [7] 快速检查
    - [8] 复习错误
  - **保留清理项目.bat**：交付前清理功能
  - **启动器实际运行测试**：
    ```bash
    # 测试启动器各菜单项功能
    启动.bat选项1 → 验证后端端口8000可访问
    启动.bat选项6 → 验证devtoolkit check输出
    ```

  **References**:
  - 项目根目录 README.md
  - `启动.bat` - 当前实现（必须保留所有菜单项）
  - `清理项目.bat` - 当前实现

  **QA Scenarios**:
  ```
  场景: 完整E2E测试
  工具: Playwright
  步骤:
    1. 运行完整E2E测试套件
    2. 验证所有页面功能
    3. 检查无控制台错误
  预期: 所有测试通过

  场景: 启动器验证
  工具: Bash
  步骤:
    1. 检查启动.bat存在
    2. 验证所有8个菜单项代码完整
    3. 验证清理项目.bat存在
    4. 运行devtoolkit check验证输出正常
  预期: 启动器功能完整保留
  ```

---

## Final Verification Wave

- [ ] F1. **Plan Compliance Audit** — 验证所有Must Have存在
- [ ] F2. **Code Quality Review** — 构建无错误
- [ ] F3. **Hands-on QA** — 所有QA场景执行通过
- [ ] F4. **Scope Fidelity Check** — 无范围蔓延

---

## Success Criteria

### 构建验证
```bash
cd frontend && npm run build  # 成功无错误
cd backend && uvicorn app.main:app --reload  # 启动成功
```

### 功能验证
- [ ] Tailwind v4正确应用（@theme配置生效）
- [ ] 6个页面全部可访问
- [ ] 侧边栏多用户角色正确显示
- [ ] AI对话支持SSE流式响应
- [ ] 状态持久化（刷新页面后状态保留）
- [ ] 状态标签颜色正确匹配
- [ ] 动效（hover scale, shadow）在按钮和卡片上正常
- [ ] **启动.bat全部8个菜单项功能正常**（实际运行测试）
- [ ] **清理项目.bat功能正常**

### UI验证
- [ ] 主背景 #0a192f（通过@theme配置）
- [ ] 卡片背景 #1e293b（通过@theme配置）
- [ ] 渐变强调色 from #00b4d8 to #00c9ff（通过@theme配置）
- [ ] 字体 Inter（通过Google Fonts引入）
- [ ] 圆角卡片 rounded-2xl
- [ ] 图标 Feather Icons线性风格
- [ ] **@theme配置生效**：自定义颜色可通过`bg-primary`, `text-card`等类名使用

---

### 技术更新总结（v2.1）

| 项目 | 原方案 | 更新后 |
|------|--------|--------|
| Tailwind版本 | v3 | **v4** |
| 配置方式 | tailwind.config.js | **@theme in CSS** |
| 构建插件 | postcss + autoprefixer | **@tailwindcss/vite** |
| 状态管理 | Zustand | **Zustand + persist** |
| AI响应 | 同步 | **SSE流式响应** |
| Ant Design | 直接删除 | **渐进式迁移** |
| 页面执行 | 并行 | **串行** |
| 启动器测试 | 文件存在检查 | **实际运行测试** |
