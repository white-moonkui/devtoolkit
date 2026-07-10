# Tailwind 纵向间距失效问题修复方案

## 问题现象

在页面中添加 `mb-12`、`mb-14`、`mb-16`、`space-y-20` 等 Tailwind 间距类，多个垂直排列的卡片/区块仍然紧紧贴在一起，没有纵向间距。

## 错误做法（❌ 无效）

```jsx
// 直接在元素上添加 mb- 类 - 无效
<div className="grid ... mb-12">
  {/* 内容 */}
</div>

<div className="bg-... mb-12">
  {/* 内容 */}
</div>

// 使用 space-y- 父容器 - 可能无效
<div className="space-y-20">
  <div>Section 1</div>
  <div>Section 2</div>
</div>
```

## 根本原因

Tailwind 4.x 的 `mb-*`（margin-bottom）间距类在某些情况下不会自动生效，可能原因：
1. CSS 变量 `--color-surface` 等被样式覆盖
2. Tailwind 4.x 间距行为有变化
3. 子元素已有自身的 margin/padding 冲突

## ✅ 有效解决方案

### 方案：独立 div + inline style 包裹

每个主要区块用**独立的 div 包裹**，在包裹的 div 上使用 `style={{ marginBottom: 'XXpx' }}`：

```jsx
return (
  <div className="max-w-[1200px] mx-auto">
    {/* Section 1: 统计卡片 */}
    <div style={{ marginBottom: '36px' }}>
      <div className="grid grid-cols-4 gap-6">
        {/* 卡片内容 */}
      </div>
    </div>

    {/* Section 2: 标题栏 */}
    <div style={{ marginBottom: '36px' }}>
      <div className="bg-... rounded-xl p-6">
        {/* 内容 */}
      </div>
    </div>

    {/* Section 3: 表格（最后一个不需要 marginBottom） */}
    <div className="bg-... rounded-xl">
      {/* 内容 */}
    </div>
  </div>
)
```

### 方案备选：如果 inline style 也不生效

```jsx
<div style={{ marginBottom: '36px', marginTop: '36px' }}>
  {/* Section */}
</div>
```

## 常用间距参考

| Tailwind | 像素值 | 适用场景 |
|----------|--------|----------|
| mb-8     | 32px    | 大区块间距 |
| mb-10   | 40px    | 大区块间距 |
| mb-12   | 48px    | 大区块间距 |
| mb-14   | 56px    | 大区块间距 |
| mb-16   | 64px    | 大区块间距 |

推荐常用值：
- **36px**：美观通用
- **48px**：宽松大气
- **12px**：紧凑（用于标题栏与表格之间）

## 涉及页面修复记录

| 日期 | 页面 | 间距值 |
|------|------|--------|
| 2026-04-21 | ReportsPage.tsx | 36px → 12px（第二处） |

---

**创建日期**：2026-04-21
**适用范围**：AI_Quality_Audit 前端项目