import { useMemo, useState } from "react";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import {
  Activity,
  Bot,
  ChevronRight,
  Database,
  History,
  LayoutDashboard,
  Menu,
  Plus,
  Settings2,
  Sparkles,
  UsersRound,
  X,
  AlertTriangle,
  BookOpen,
} from "lucide-react";
import { useMeta } from "../lib/meta";
import { ErrorBanner } from "./ui";

const NAV_GROUPS = [
  {
    label: "工作区",
    items: [
      { to: "/", label: "工作台", icon: LayoutDashboard, end: true },
      { to: "/history", label: "任务历史", icon: History },
    ],
  },
  {
    label: "资产",
    items: [
      { to: "/agents", label: "智能体管理", icon: Bot },
      { to: "/catalog", label: "用户与商品", icon: UsersRound },
    ],
  },
  {
    label: "系统",
    items: [{ to: "/settings", label: "设置", icon: Settings2 }],
  },
];

function breadcrumb(pathname: string): string {
  if (pathname === "/") return "工作台";
  if (pathname.startsWith("/runs/")) return "任务运行详情";
  if (pathname.startsWith("/agents")) return "智能体管理";
  if (pathname.startsWith("/catalog")) return "用户与商品";
  if (pathname.startsWith("/history")) return "任务历史";
  if (pathname.startsWith("/settings")) return "设置";
  if (pathname.startsWith("/compare")) return "运行对比";
  return "AI Commerce Studio";
}

export function Layout() {
  const { health, settings, error, refresh } = useMeta();
  const location = useLocation();
  const [mobileOpen, setMobileOpen] = useState(false);
  const pageTitle = useMemo(() => breadcrumb(location.pathname), [location.pathname]);

  const modeLabel = settings?.model_mode === "deepseek" ? "DeepSeek" : "Mock";
  const modeWarning = settings?.model_mode === "deepseek" && !settings.deepseek_configured;

  const sidebar = (
    <div className="flex h-full flex-col">
      <div className="flex items-center gap-3 px-5 pb-6 pt-6">
        <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-clay-500 font-display text-lg text-white shadow-lg shadow-clay-500/20">
          商
        </div>
        <div className="min-w-0">
          <p className="truncate font-display text-[17px] tracking-tight text-paper-50">AI Commerce</p>
          <p className="text-[10px] uppercase tracking-[0.24em] text-paper-400/70">Studio · 模拟平台</p>
        </div>
      </div>

      <nav className="flex-1 overflow-y-auto px-3">
        {NAV_GROUPS.map((group) => (
          <div key={group.label} className="mb-5">
            <p className="mb-2 px-3 text-[10px] font-medium uppercase tracking-[0.18em] text-paper-400/45">{group.label}</p>
            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <NavLink
                    key={item.to}
                    to={item.to}
                    end={item.end}
                    onClick={() => setMobileOpen(false)}
                    className={({ isActive }) =>
                      `group flex items-center gap-3 rounded-xl px-3 py-2.5 text-[13px] transition ${
                        isActive
                          ? "bg-white/[0.09] text-paper-50"
                          : "text-paper-300/80 hover:bg-white/[0.05] hover:text-paper-100"
                      }`
                    }
                  >
                    {({ isActive }) => (
                      <>
                        <Icon className={`h-4 w-4 ${isActive ? "text-clay-300" : "text-paper-400/70 group-hover:text-paper-200"}`} />
                        <span className="flex-1">{item.label}</span>
                        {isActive ? <span className="h-1.5 w-1.5 rounded-full bg-clay-400" /> : null}
                      </>
                    )}
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      <div className="mx-3 mb-3 rounded-xl border border-white/[0.07] bg-white/[0.03] p-3">
        <div className="flex items-center justify-between text-[11px] text-paper-400/70">
          <span className="inline-flex items-center gap-1.5">
            <span className={`h-1.5 w-1.5 rounded-full ${error ? "bg-red-400" : "bg-emerald-400"}`} />
            {error ? "后端未连接" : "后端已连接"}
          </span>
          <span className="font-mono text-[10px]">v{health?.version ?? "1.0.0"}</span>
        </div>
        <div className="mt-3 grid grid-cols-3 gap-1.5 text-center">
          {[
            { icon: UsersRound, value: health?.counts.users ?? 0, label: "用户" },
            { icon: Database, value: health?.counts.products ?? 0, label: "商品" },
            { icon: Bot, value: health?.counts.agents ?? 0, label: "智能体" },
          ].map((stat) => (
            <div key={stat.label} className="rounded-lg bg-white/[0.04] px-1 py-2">
              <p className="font-display text-base text-paper-100">{stat.value}</p>
              <p className="text-[10px] text-paper-400/60">{stat.label}</p>
            </div>
          ))}
        </div>
        <div className="mt-3 flex items-center justify-between rounded-lg bg-white/[0.04] px-2.5 py-2">
          <span className="text-[10px] uppercase tracking-wider text-paper-400/60">当前模型</span>
          <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${modeWarning ? "bg-amber-400/15 text-amber-300" : "bg-emerald-400/15 text-emerald-300"}`}>
            {modeLabel}
          </span>
        </div>
      </div>
      <div className="px-5 pb-5 text-[10px] leading-relaxed text-paper-400/40">
        仅用于模拟演示，不产生真实交易、支付或营销触达。
      </div>
    </div>
  );

  return (
    <div className="min-h-screen">
      <aside className="sidebar-grain fixed inset-y-0 left-0 z-40 hidden w-[248px] bg-ink-900 lg:block">{sidebar}</aside>

      {mobileOpen ? (
        <div className="fixed inset-0 z-50 lg:hidden">
          <div className="absolute inset-0 bg-ink-900/50 backdrop-blur-sm" onClick={() => setMobileOpen(false)} />
          <aside className="sidebar-grain absolute inset-y-0 left-0 w-[276px] bg-ink-900 shadow-lift">
            <button
              type="button"
              className="absolute right-3 top-3 rounded-lg p-1.5 text-paper-400 hover:bg-white/10"
              onClick={() => setMobileOpen(false)}
              aria-label="关闭菜单"
            >
              <X className="h-4 w-4" />
            </button>
            {sidebar}
          </aside>
        </div>
      ) : null}

      <div className="lg:pl-[248px]">
        <header className="sticky top-0 z-30 border-b border-ink-900/[0.06] bg-paper-100/85 backdrop-blur-md">
          <div className="flex h-16 items-center gap-3 px-4 sm:px-6 lg:px-8">
            <button
              type="button"
              className="rounded-lg p-2 text-ink-500 hover:bg-ink-900/5 lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="打开菜单"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-1.5 text-[11px] text-ink-400">
                <span>AI Commerce Studio</span>
                <ChevronRight className="h-3 w-3" />
                <span className="rounded-full bg-ink-900/[0.05] px-2 py-0.5 text-ink-600">{pageTitle}</span>
              </div>
              <div className="mt-0.5 flex items-center gap-2">
                <span className="hidden text-[11px] text-ink-400 sm:inline">模拟 AI 电商 · 智能体编排 · 透明评分</span>
              </div>
            </div>

            <div className="hidden items-center gap-2 md:flex">
              <div className="flex items-center gap-1.5 rounded-full border border-ink-900/10 bg-white/60 px-2.5 py-1 text-[11px] text-ink-500">
                <span className={`h-1.5 w-1.5 rounded-full ${modeWarning ? "bg-amber-500" : "bg-emerald-500"}`} />
                {modeLabel} 模式
                {modeWarning ? <span className="text-amber-600">· 未配置 Key</span> : null}
              </div>
              <a
                href="/api/openapi.json"
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-full border border-ink-900/10 bg-white/60 px-2.5 py-1 text-[11px] text-ink-500 transition hover:bg-white"
              >
                <BookOpen className="h-3.5 w-3.5" />
                API
              </a>
            </div>

            <NavLink to="/" className="btn-primary !px-3.5 !py-2 text-[12px]">
              <Plus className="h-4 w-4" />
              <span className="hidden sm:inline">新建任务</span>
            </NavLink>
          </div>
        </header>

        {error ? (
          <div className="px-4 pt-4 sm:px-6 lg:px-8">
            <ErrorBanner message={`无法连接后端 API（${error}）。请确认已在 8000 端口启动 FastAPI。`} onRetry={refresh} />
          </div>
        ) : null}

        {modeWarning ? (
          <div className="px-4 pt-4 sm:px-6 lg:px-8">
            <div className="flex items-start gap-2 rounded-xl border border-amber-200 bg-amber-50/80 px-4 py-2.5 text-xs text-amber-800">
              <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0" />
              当前设置为 DeepSeek 模式，但未检测到 <code className="font-mono">DEEPSEEK_API_KEY</code>。任务会明确降级到
              Mock LLM，并在步骤与稳定性评分中标注，不会伪装成真实模型调用。
            </div>
          </div>
        ) : null}

        <main className="px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <Outlet />
        </main>
        <footer className="border-t border-ink-900/[0.06] px-6 py-5 text-center text-[11px] text-ink-400/70 lg:px-8">
          <span className="inline-flex items-center gap-1.5">
            <Sparkles className="h-3 w-3" />
            AI Commerce Studio · 本地 Mock 可完整运行 · 数据持久化于 SQLite
          </span>
        </footer>
      </div>
    </div>
  );
}
