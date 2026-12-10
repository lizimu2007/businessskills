import { Component } from "react";
import type { ErrorInfo, ReactNode } from "react";
import { BrowserRouter, Link, Route, Routes } from "react-router-dom";
import { AlertTriangle, ArrowLeft, Sparkles } from "lucide-react";
import { Layout } from "./components/Layout";
import { MetaProvider } from "./lib/meta";
import { ToastProvider } from "./components/Toast";
import { Workbench } from "./pages/Workbench";
import { RunDetailPage } from "./pages/RunDetail";
import { AgentsPage } from "./pages/Agents";
import { CatalogPage } from "./pages/Catalog";
import { HistoryPage } from "./pages/History";
import { ComparePage } from "./pages/Compare";
import { SettingsPage } from "./pages/Settings";

class ErrorBoundary extends Component<{ children: ReactNode }, { error: Error | null }> {
  state = { error: null as Error | null };

  static getDerivedStateFromError(error: Error) {
    return { error };
  }

  componentDidCatch(error: Error, info: ErrorInfo) {
    console.error("页面渲染异常", error, info);
  }

  render() {
    if (this.state.error) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-paper-100 px-4">
          <div className="card max-w-lg p-6 text-center">
            <div className="mx-auto mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-red-50">
              <AlertTriangle className="h-5 w-5 text-red-600" />
            </div>
            <h1 className="font-display text-2xl text-ink-900">页面遇到异常</h1>
            <p className="mt-2 text-sm leading-relaxed text-ink-400">
              界面渲染出错，但没有丢失任何后端数据。你可以刷新页面，或返回工作台继续。
            </p>
            <pre className="mt-3 max-h-32 overflow-auto rounded-lg bg-ink-900/[0.04] p-2 text-left text-[10px] text-ink-500">{this.state.error.message}</pre>
            <div className="mt-4 flex justify-center gap-2">
              <button type="button" className="btn-primary" onClick={() => window.location.reload()}>刷新页面</button>
              <a href="/" className="btn-ghost">返回工作台</a>
            </div>
          </div>
        </div>
      );
    }
    return this.props.children;
  }
}

function NotFound() {
  return (
    <div className="flex min-h-[50vh] flex-col items-center justify-center text-center">
      <p className="font-display text-[80px] leading-none text-ink-200">404</p>
      <h1 className="mt-2 font-display text-2xl text-ink-900">这个页面不存在</h1>
      <p className="mt-2 text-sm text-ink-400">链接可能已失效，或任务 ID 输入有误。</p>
      <Link to="/" className="btn-primary mt-5">
        <Sparkles className="h-4 w-4" />
        返回工作台
      </Link>
    </div>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <MetaProvider>
          <ToastProvider>
            <Routes>
              <Route element={<Layout />}>
                <Route index element={<Workbench />} />
                <Route path="runs/:id" element={<RunDetailPage />} />
                <Route path="agents" element={<AgentsPage />} />
                <Route path="catalog" element={<CatalogPage />} />
                <Route path="history" element={<HistoryPage />} />
                <Route path="compare" element={<ComparePage />} />
                <Route path="settings" element={<SettingsPage />} />
                <Route path="*" element={<NotFound />} />
              </Route>
            </Routes>
          </ToastProvider>
        </MetaProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
