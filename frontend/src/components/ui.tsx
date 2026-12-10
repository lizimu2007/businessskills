import { useEffect, useState } from "react";
import type { ReactNode } from "react";
import { AlertTriangle, Check, Copy, Loader2, X, Inbox } from "lucide-react";
import type { Status } from "../types";
import { STATUS_LABELS } from "../types";
import { STATUS_STYLES, STATUS_DOT, truncate } from "../lib/utils";
import { useToast } from "./Toast";

export function StatusPill({ status, className = "" }: { status: Status; className?: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${STATUS_STYLES[status]} ${className}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${STATUS_DOT[status]} ${status === "running" ? "animate-pulse-soft" : ""}`} />
      {STATUS_LABELS[status] ?? status}
    </span>
  );
}

export function ProgressBar({
  value,
  className = "",
  tone = "clay",
}: {
  value: number;
  className?: string;
  tone?: "clay" | "moss" | "ink";
}) {
  const color = tone === "moss" ? "bg-moss-500" : tone === "ink" ? "bg-ink-800" : "bg-clay-500";
  return (
    <div className={`h-1.5 w-full overflow-hidden rounded-full bg-ink-900/[0.07] ${className}`}>
      <div
        className={`h-full rounded-full ${color} transition-[width] duration-500`}
        style={{ width: `${Math.max(0, Math.min(100, value))}%` }}
      />
    </div>
  );
}

export function Spinner({ label = "加载中", className = "" }: { label?: string; className?: string }) {
  return (
    <div className={`flex items-center justify-center gap-2 py-10 text-sm text-ink-400 ${className}`}>
      <Loader2 className="h-4 w-4 animate-spin" />
      {label}
    </div>
  );
}

export function ErrorBanner({ message, onRetry }: { message: string; onRetry?: () => void }) {
  if (!message) return null;
  return (
    <div className="flex items-start gap-2.5 rounded-xl border border-red-200 bg-red-50/80 px-4 py-3 text-sm text-red-700">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="flex-1 leading-relaxed">{message}</div>
      {onRetry ? (
        <button type="button" onClick={onRetry} className="text-xs font-medium underline underline-offset-2">
          重试
        </button>
      ) : null}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-2xl border border-dashed border-ink-900/10 bg-paper-50/60 px-6 py-14 text-center">
      <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-full bg-ink-900/[0.04]">
        <Inbox className="h-5 w-5 text-ink-400" />
      </div>
      <p className="text-sm font-medium text-ink-700">{title}</p>
      {description ? <p className="mt-1 max-w-md text-xs leading-relaxed text-ink-400">{description}</p> : null}
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}

export function Modal({
  open,
  onClose,
  title,
  subtitle,
  children,
  footer,
  width = "max-w-3xl",
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
  width?: string;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    const previous = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    return () => {
      document.removeEventListener("keydown", onKey);
      document.body.style.overflow = previous;
    };
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[70] flex items-start justify-center overflow-y-auto p-4 sm:p-6">
      <div className="fixed inset-0 bg-ink-900/45 backdrop-blur-[2px]" onClick={onClose} aria-hidden />
      <div
        role="dialog"
        aria-modal="true"
        aria-label={title}
        className={`relative z-10 my-4 w-full ${width} overflow-hidden rounded-2xl border border-white/20 bg-paper-50 shadow-lift animate-fade-up`}
      >
        <div className="flex items-start justify-between gap-4 border-b border-ink-900/[0.07] px-5 py-4 sm:px-6">
          <div>
            <h2 className="font-display text-xl text-ink-900">{title}</h2>
            {subtitle ? <p className="mt-1 text-xs leading-relaxed text-ink-400">{subtitle}</p> : null}
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1.5 text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700" aria-label="关闭">
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="max-h-[calc(90vh-140px)] overflow-y-auto px-5 py-5 sm:px-6">{children}</div>
        {footer ? <div className="flex flex-wrap items-center justify-end gap-2 border-t border-ink-900/[0.07] bg-white/50 px-5 py-3.5 sm:px-6">{footer}</div> : null}
      </div>
    </div>
  );
}

export function Drawer({
  open,
  onClose,
  title,
  subtitle,
  children,
  footer,
}: {
  open: boolean;
  onClose: () => void;
  title: string;
  subtitle?: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  if (!open) return null;
  return (
    <div className="fixed inset-0 z-[70]">
      <div className="absolute inset-0 bg-ink-900/40 backdrop-blur-[2px]" onClick={onClose} aria-hidden />
      <aside className="absolute right-0 top-0 flex h-full w-full max-w-xl flex-col border-l border-ink-900/10 bg-paper-50 shadow-lift">
        <div className="flex items-start justify-between gap-4 border-b border-ink-900/[0.07] px-5 py-4">
          <div>
            <h2 className="font-display text-xl text-ink-900">{title}</h2>
            {subtitle ? <p className="mt-1 text-xs text-ink-400">{subtitle}</p> : null}
          </div>
          <button type="button" onClick={onClose} className="rounded-lg p-1.5 text-ink-400 hover:bg-ink-900/5" aria-label="关闭">
            <X className="h-4 w-4" />
          </button>
        </div>
        <div className="flex-1 overflow-y-auto px-5 py-5">{children}</div>
        {footer ? <div className="border-t border-ink-900/[0.07] bg-white/50 px-5 py-3.5">{footer}</div> : null}
      </aside>
    </div>
  );
}

export function ConfirmDialog({
  open,
  title,
  description,
  confirmText = "确认",
  danger = false,
  onCancel,
  onConfirm,
  busy = false,
}: {
  open: boolean;
  title: string;
  description: string;
  confirmText?: string;
  danger?: boolean;
  onCancel: () => void;
  onConfirm: () => void;
  busy?: boolean;
}) {
  return (
    <Modal
      open={open}
      onClose={onCancel}
      title={title}
      width="max-w-md"
      footer={
        <>
          <button type="button" className="btn-ghost" onClick={onCancel} disabled={busy}>
            取消
          </button>
          <button type="button" className={danger ? "btn-danger" : "btn-primary"} onClick={onConfirm} disabled={busy}>
            {busy ? "处理中…" : confirmText}
          </button>
        </>
      }
    >
      <p className="text-sm leading-relaxed text-ink-500">{description}</p>
    </Modal>
  );
}

export function CopyButton({ value, label = "复制" }: { value: string; label?: string }) {
  const toast = useToast();
  const [copied, setCopied] = useState(false);
  return (
    <button
      type="button"
      className="inline-flex items-center gap-1 rounded-md px-1.5 py-1 text-[11px] text-ink-400 transition hover:bg-ink-900/5 hover:text-ink-700"
      onClick={async () => {
        try {
          await navigator.clipboard.writeText(value);
          setCopied(true);
          window.setTimeout(() => setCopied(false), 1500);
          toast("已复制到剪贴板");
        } catch {
          toast("复制失败，请手动选择文本", "error");
        }
      }}
      title={truncate(value, 80)}
    >
      {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
      {copied ? "已复制" : label}
    </button>
  );
}

export function JsonBlock({ value, maxHeight = 340 }: { value: unknown; maxHeight?: number }) {
  return (
    <pre className="json-block" style={{ maxHeight }}>
      {JSON.stringify(value, null, 2)}
    </pre>
  );
}
