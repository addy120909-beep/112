# Mission Control Visual Tokens

## 1. Token 原则

视觉目标是浅色科技风、高密度仪表盘、蓝白色调、玻璃拟态卡片和细线边框。Token 必须便于 React CSS variables 和 PySide QSS 同步实现，避免只写抽象形容词。

第一版不追求复杂装饰。可读性、source label、风险状态和审计边界优先于光效。

## 2. 颜色 Token

| Token | CSS variable | 值 | 用途 |
| --- | --- | --- | --- |
| `background` | `--mc-bg` | `#f4faff` | 应用背景 |
| `backgroundSubtle` | `--mc-bg-subtle` | `#f8fbff` | 次级背景 |
| `surface` | `--mc-card` | `rgba(255, 255, 255, 0.88)` | 主卡片 |
| `surfaceSolid` | `--mc-card-solid` | `#ffffff` | 不透明卡片 |
| `surfaceElevated` | `--mc-card-elevated` | `rgba(255, 255, 255, 0.96)` | 高层卡片、弹层 |
| `surfaceSoft` | `--mc-card-soft` | `#fbfdff` | metric 子卡 |
| `border` | `--mc-border` | `#cfe2ff` | 主边框 |
| `borderStrong` | `--mc-border-strong` | `#9fc8ff` | active/focus 边框 |
| `borderSubtle` | `--mc-border-subtle` | `#e5f0ff` | 网格和分隔线 |
| `primary` | `--mc-blue` | `#1d7cff` | 主强调蓝 |
| `primaryDeep` | `--mc-blue-deep` | `#0f5ecb` | 强强调文字 |
| `primarySoft` | `--mc-blue-soft` | `#eaf4ff` | 蓝色 chip 背景 |
| `success` | `--mc-green` | `#039855` | 健康、通过、在线 |
| `successSoft` | `--mc-green-soft` | `#e9f8f0` | 成功背景 |
| `warning` | `--mc-orange` | `#c57905` | 风险、等待、降级 |
| `warningSoft` | `--mc-orange-soft` | `#fff7e8` | 风险背景 |
| `danger` | `--mc-red` | `#d92d20` | 错误、异常、否决 |
| `dangerSoft` | `--mc-red-soft` | `#fff1f0` | 错误背景 |
| `info` | `--mc-cyan` | `#00a8d8` | 实时流、信息 |
| `infoSoft` | `--mc-cyan-soft` | `#e7f7ff` | 信息背景 |
| `textPrimary` | `--mc-text-main` | `#10213b` | 主文字 |
| `textSecondary` | `--mc-text-subtle` | `#536276` | 次级文字 |
| `textMuted` | `--mc-text-muted` | `#7a8aa0` | 弱提示 |
| `textInverse` | `--mc-text-inverse` | `#ffffff` | 深色 chip 文字 |
| `gridLine` | `--mc-grid-line` | `#dbeafe` | 图表网格 |
| `glow` | `--mc-glow` | `rgba(29, 124, 255, 0.20)` | 轻微蓝色光晕 |

## 3. 状态颜色语义

| 状态 | 主色 | 背景 | 说明 |
| --- | --- | --- | --- |
| live/healthy | `--mc-green` 或 `--mc-cyan` | `--mc-cyan-soft` | 实时流健康，仍只读 |
| replay | `--mc-blue` | `--mc-blue-soft` | 回放，不是实时 |
| degraded/stale/reconnecting | `--mc-orange` | `--mc-orange-soft` | 降级、过期、重连 |
| fallback/missing/snapshot | `--mc-text-subtle` | `--mc-card-soft` | 回退或快照 |
| error/risk veto | `--mc-red` | `--mc-red-soft` | 异常、否决、高风险 |
| audit-only | `--mc-text-subtle` | `#f6f8fb` | 仅审计、只读显示 |

## 4. Radius Token

| Token | CSS variable | 值 |
| --- | --- | --- |
| `radius.card` | `--mc-radius-card` | `8px` |
| `radius.panel` | `--mc-radius-panel` | `8px` |
| `radius.metric` | `--mc-radius-metric` | `6px` |
| `radius.chip` | `--mc-radius-chip` | `999px` |
| `radius.control` | `--mc-radius-control` | `6px` |

## 5. Shadow 和 Border Token

| Token | CSS variable | 值 |
| --- | --- | --- |
| `shadow.card` | `--mc-shadow-card` | `0 10px 32px rgba(56, 116, 198, 0.08)` |
| `shadow.raised` | `--mc-shadow-raised` | `0 16px 44px rgba(56, 116, 198, 0.12)` |
| `shadow.none` | `--mc-shadow-none` | `none` |
| `border.card` | `--mc-border-card` | `1px solid var(--mc-border)` |
| `border.active` | `--mc-border-active` | `1px solid var(--mc-border-strong)` |
| `border.danger` | `--mc-border-danger` | `1px solid #f4a7a0` |

## 6. Spacing Token

| Token | CSS variable | 值 |
| --- | --- | --- |
| `spacing.2xs` | `--mc-space-2xs` | `2px` |
| `spacing.xs` | `--mc-space-xs` | `4px` |
| `spacing.sm` | `--mc-space-sm` | `8px` |
| `spacing.md` | `--mc-space-md` | `12px` |
| `spacing.lg` | `--mc-space-lg` | `16px` |
| `spacing.xl` | `--mc-space-xl` | `20px` |
| `spacing.page` | `--mc-space-page` | `16px` |
| `spacing.grid` | `--mc-space-grid` | `12px` |
| `spacing.card` | `--mc-space-card` | `12px` |

## 7. Typography Token

| Token | CSS variable | 值 |
| --- | --- | --- |
| `font.family` | `--mc-font-family` | `Inter, "Microsoft YaHei", "Segoe UI", Arial, sans-serif` |
| `fontSize.appTitle` | `--mc-font-app-title` | `18px` |
| `fontSize.panelTitle` | `--mc-font-panel-title` | `14px` |
| `fontSize.cardTitle` | `--mc-font-card-title` | `13px` |
| `fontSize.body` | `--mc-font-body` | `12px` |
| `fontSize.secondary` | `--mc-font-secondary` | `11px` |
| `fontSize.metric` | `--mc-font-metric` | `18px` |
| `fontSize.heroMetric` | `--mc-font-hero-metric` | `20px` |
| `fontWeight.regular` | `--mc-weight-regular` | `400` |
| `fontWeight.medium` | `--mc-weight-medium` | `600` |
| `fontWeight.semibold` | `--mc-weight-semibold` | `700` |
| `fontWeight.bold` | `--mc-weight-bold` | `800` |
| `fontWeight.black` | `--mc-weight-black` | `900` |
| `lineHeight.tight` | `--mc-line-tight` | `1.2` |
| `lineHeight.normal` | `--mc-line-normal` | `1.45` |
| `lineHeight.relaxed` | `--mc-line-relaxed` | `1.6` |

正文不得小于 `11px`。高密度区域可以使用 `11px` 次级说明，但 P0 状态、风险和 source label 必须保持可读。

## 8. CSS Variables 建议

```css
:root {
  --mc-bg: #f4faff;
  --mc-bg-subtle: #f8fbff;
  --mc-card: rgba(255, 255, 255, 0.88);
  --mc-card-solid: #ffffff;
  --mc-card-elevated: rgba(255, 255, 255, 0.96);
  --mc-card-soft: #fbfdff;

  --mc-border: #cfe2ff;
  --mc-border-strong: #9fc8ff;
  --mc-border-subtle: #e5f0ff;
  --mc-border-card: 1px solid var(--mc-border);
  --mc-border-active: 1px solid var(--mc-border-strong);
  --mc-border-danger: 1px solid #f4a7a0;

  --mc-blue: #1d7cff;
  --mc-blue-deep: #0f5ecb;
  --mc-blue-soft: #eaf4ff;
  --mc-green: #039855;
  --mc-green-soft: #e9f8f0;
  --mc-orange: #c57905;
  --mc-orange-soft: #fff7e8;
  --mc-red: #d92d20;
  --mc-red-soft: #fff1f0;
  --mc-cyan: #00a8d8;
  --mc-cyan-soft: #e7f7ff;

  --mc-text-main: #10213b;
  --mc-text-subtle: #536276;
  --mc-text-muted: #7a8aa0;
  --mc-text-inverse: #ffffff;
  --mc-grid-line: #dbeafe;
  --mc-glow: rgba(29, 124, 255, 0.20);

  --mc-radius-card: 8px;
  --mc-radius-panel: 8px;
  --mc-radius-metric: 6px;
  --mc-radius-chip: 999px;
  --mc-radius-control: 6px;

  --mc-shadow-card: 0 10px 32px rgba(56, 116, 198, 0.08);
  --mc-shadow-raised: 0 16px 44px rgba(56, 116, 198, 0.12);
  --mc-shadow-none: none;

  --mc-space-2xs: 2px;
  --mc-space-xs: 4px;
  --mc-space-sm: 8px;
  --mc-space-md: 12px;
  --mc-space-lg: 16px;
  --mc-space-xl: 20px;
  --mc-space-page: 16px;
  --mc-space-grid: 12px;
  --mc-space-card: 12px;

  --mc-font-family: Inter, "Microsoft YaHei", "Segoe UI", Arial, sans-serif;
  --mc-font-app-title: 18px;
  --mc-font-panel-title: 14px;
  --mc-font-card-title: 13px;
  --mc-font-body: 12px;
  --mc-font-secondary: 11px;
  --mc-font-metric: 18px;
  --mc-font-hero-metric: 20px;
  --mc-weight-regular: 400;
  --mc-weight-medium: 600;
  --mc-weight-semibold: 700;
  --mc-weight-bold: 800;
  --mc-weight-black: 900;
  --mc-line-tight: 1.2;
  --mc-line-normal: 1.45;
  --mc-line-relaxed: 1.6;
}
```

## 9. PySide QSS 对应建议

现有 `src/trading_system/mission_control/theme.py` 已包含接近目标的 QSS。后续工程实现应把上面的 token 映射到：

- `QWidget#MissionControlRoot`：`--mc-bg` 和浅蓝渐变。
- `QFrame#TopStatusBar`、`QFrame#V3Panel`：`--mc-card`、`--mc-border`、`--mc-radius-card`。
- `QFrame#V3MetricCard`、`QFrame#V3SceneCard`：`--mc-card-soft`、`--mc-border-subtle`。
- `QLabel#SourceBadge`：按 source tone 映射 live/replay/degraded/fallback/error。
- `QLabel#V3MetricValue`、`QLabel#HeroValue`：metric 字号和权重。
- `QProgressBar`：`--mc-blue` 到 `--mc-cyan` 渐变。

QSS 与 CSS 不必 1:1 共享文件，但颜色、字号、间距和状态语义必须一致。

