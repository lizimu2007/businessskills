import { useEffect, useMemo, useState } from "react";
import {
  CheckCircle2,
  FileJson,
  Loader2,
  Package,
  Search,
  ShieldAlert,
  Sparkles,
  Upload,
  UserRound,
  UsersRound,
} from "lucide-react";
import type { ImportResult, Product, UserProfile } from "../types";
import { api, errorMessage } from "../api/client";
import { CITY_TIERS, LIFECYCLES, PRICE_BANDS, fmtDate, fmtMoney, fmtNumber, initials, prettyJson } from "../lib/utils";
import { PageHeader } from "../components/PageHeader";
import { CopyButton, Drawer, EmptyState, ErrorBanner, Modal, Spinner } from "../components/ui";
import { useToast } from "../components/Toast";

const USER_SAMPLE = [
  {
    name: "林晚晴",
    gender: "女",
    age: 28,
    city: "上海",
    city_tier: "一线",
    lifecycle_stage: "高价值",
    preferred_categories: ["美妆护肤", "咖啡饮品"],
    price_band: "中高",
    activity_score: 92,
    orders_count: 18,
    total_spend: 12860,
    avg_order_value: 714,
    last_active_days: 2,
    tags: ["成分党", "熬夜党", "通勤白领"],
    behavior_summary: "高频复购，对成分与真实测评敏感。",
    consent_marketing: true,
  },
];

const PRODUCT_SAMPLE = [
  {
    title: "云顶冷萃咖啡液 8 条装",
    brand: "山昼",
    category: "咖啡饮品",
    sub_category: "冷萃液",
    price: 89,
    original_price: 119,
    cost: 32,
    stock: 860,
    rating: 4.9,
    review_count: 3240,
    selling_points: ["12 小时低温冷萃", "0 糖 0 脂", "独立锁鲜条装"],
    attributes: { 规格: "25ml×8", 烘焙度: "中浅烘" },
    target_audience: ["咖啡续命", "控糖", "通勤白领"],
    comment_summary: "用户称赞干净顺口、携带方便。",
  },
];

type Selection =
  | { kind: "user"; item: UserProfile }
  | { kind: "product"; item: Product }
  | null;

export function CatalogPage() {
  const toast = useToast();
  const [tab, setTab] = useState<"users" | "products">("users");
  const [users, setUsers] = useState<UserProfile[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [q, setQ] = useState("");
  const [cityTier, setCityTier] = useState("");
  const [lifecycle, setLifecycle] = useState("");
  const [priceBand, setPriceBand] = useState("");
  const [category, setCategory] = useState("");
  const [selection, setSelection] = useState<Selection>(null);

  const [importOpen, setImportOpen] = useState(false);
  const [importKind, setImportKind] = useState<"users" | "products">("users");
  const [importText, setImportText] = useState(prettyJson(USER_SAMPLE));
  const [importBusy, setImportBusy] = useState(false);
  const [importResult, setImportResult] = useState<ImportResult | null>(null);
  const [importError, setImportError] = useState("");

  const load = async () => {
    try {
      const [userResponse, productResponse] = await Promise.all([api.users({ limit: 200 }), api.products({ limit: 200 })]);
      setUsers(userResponse.items);
      setProducts(productResponse.items);
      setError("");
    } catch (exception) {
      setError(errorMessage(exception));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    void load();
  }, []);

  const categories = useMemo(() => Array.from(new Set(products.map((product) => product.category))), [products]);

  const filteredUsers = useMemo(() => {
    const key = q.trim().toLowerCase();
    return users.filter((user) => {
      if (cityTier && user.city_tier !== cityTier) return false;
      if (lifecycle && user.lifecycle_stage !== lifecycle) return false;
      if (priceBand && user.price_band !== priceBand) return false;
      if (!key) return true;
      return [user.name_masked, user.id, user.city, user.behavior_summary, ...(user.tags || []), ...(user.preferred_categories || [])]
        .join(" ")
        .toLowerCase()
        .includes(key);
    });
  }, [users, q, cityTier, lifecycle, priceBand]);

  const filteredProducts = useMemo(() => {
    const key = q.trim().toLowerCase();
    return products.filter((product) => {
      if (category && product.category !== category) return false;
      if (!key) return true;
      return [product.title, product.brand, product.category, product.comment_summary, ...(product.selling_points || [])]
        .join(" ")
        .toLowerCase()
        .includes(key);
    });
  }, [products, q, category]);

  const openImport = (kind: "users" | "products") => {
    setImportKind(kind);
    setImportText(prettyJson(kind === "users" ? USER_SAMPLE : PRODUCT_SAMPLE));
    setImportResult(null);
    setImportError("");
    setImportOpen(true);
  };

  const doImport = async (dryRun: boolean) => {
    setImportBusy(true);
    setImportError("");
    setImportResult(null);
    try {
      const parsed = JSON.parse(importText);
      const items = Array.isArray(parsed) ? parsed : [parsed];
      if (!items.length) throw new Error("至少需要一条数据");
      const result = await (importKind === "users" ? api.importUsers(items, dryRun) : api.importProducts(items, dryRun));
      setImportResult(result);
      if (!dryRun) {
        await load();
        toast(`已导入 ${result.imported} 条，跳过 ${result.skipped} 条`);
      }
    } catch (exception) {
      setImportError(errorMessage(exception));
    } finally {
      setImportBusy(false);
    }
  };

  if (loading) {
    return (
      <div className="card p-6">
        <Spinner label="正在加载用户与商品…" />
      </div>
    );
  }

  return (
    <div className="animate-fade-up">
      <PageHeader
        eyebrow="Catalog / 用户与商品"
        title="种子数据与 JSON 接入"
        description="30 个中文用户画像、20 个商品与订单/评论摘要。所有联系方式均脱敏展示，导入数据会经过 Schema 校验。"
        actions={
          <>
            <button type="button" className="btn-ghost" onClick={() => openImport(tab === "users" ? "users" : "products")}>
              <Upload className="h-4 w-4" />
              导入 JSON
            </button>
            <button type="button" className="btn-primary" onClick={() => void load()}>
              <Sparkles className="h-4 w-4" />
              刷新数据
            </button>
          </>
        }
      />

      {error ? <ErrorBanner message={error} onRetry={() => void load()} /> : null}

      <div className="mb-4 grid grid-cols-2 gap-2.5 sm:grid-cols-4">
        {[
          { label: "用户画像", value: users.length, hint: `${users.filter((user) => user.consent_marketing).length} 人授权触达` },
          { label: "商品", value: products.length, hint: `${categories.length} 个类目` },
          { label: "覆盖城市", value: new Set(users.map((user) => user.city.split("·")[0])).size, hint: "一线至二线" },
          { label: "未授权触达", value: users.filter((user) => !user.consent_marketing).length, hint: "营销需排除" },
        ].map((item) => (
          <div key={item.label} className="card px-4 py-3.5">
            <p className="text-[10px] uppercase tracking-[0.12em] text-ink-400">{item.label}</p>
            <p className="stat-value mt-1">{item.value}</p>
            <p className="mt-0.5 text-[10px] text-ink-400">{item.hint}</p>
          </div>
        ))}
      </div>

      <div className="card mb-4 p-3.5">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center">
          <div className="flex rounded-lg bg-ink-900/[0.04] p-0.5">
            {(
              [
                { key: "users" as const, label: `用户 ${users.length}`, icon: UsersRound },
                { key: "products" as const, label: `商品 ${products.length}`, icon: Package },
              ]
            ).map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.key}
                  type="button"
                  onClick={() => setTab(item.key)}
                  className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 text-[11px] transition ${tab === item.key ? "bg-white text-ink-800 shadow-sm" : "text-ink-400 hover:text-ink-700"}`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </button>
              );
            })}
          </div>
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-300" />
            <input className="input pl-9" placeholder={tab === "users" ? "搜索姓名、城市、标签、行为摘要…" : "搜索标题、品牌、卖点、评论摘要…"} value={q} onChange={(event) => setQ(event.target.value)} />
          </div>
          {tab === "users" ? (
            <div className="flex flex-wrap items-center gap-1.5">
              <select className="input !w-auto !py-1.5 text-[11px]" value={cityTier} onChange={(event) => setCityTier(event.target.value)} aria-label="城市层级">
                <option value="">全部层级</option>
                {CITY_TIERS.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select className="input !w-auto !py-1.5 text-[11px]" value={lifecycle} onChange={(event) => setLifecycle(event.target.value)} aria-label="生命周期">
                <option value="">全部生命周期</option>
                {LIFECYCLES.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
              <select className="input !w-auto !py-1.5 text-[11px]" value={priceBand} onChange={(event) => setPriceBand(event.target.value)} aria-label="价格带">
                <option value="">全部价格带</option>
                {PRICE_BANDS.map((item) => <option key={item} value={item}>{item}</option>)}
              </select>
            </div>
          ) : (
            <div className="flex flex-wrap items-center gap-1.5">
              <button type="button" onClick={() => setCategory("")} className={`rounded-full px-2.5 py-1 text-[11px] ${category === "" ? "bg-ink-900 text-paper-50" : "bg-ink-900/[0.04] text-ink-500"}`}>全部</button>
              {categories.map((item) => (
                <button key={item} type="button" onClick={() => setCategory(item)} className={`rounded-full px-2.5 py-1 text-[11px] ${category === item ? "bg-ink-900 text-paper-50" : "bg-ink-900/[0.04] text-ink-500 hover:bg-ink-900/[0.08]"}`}>{item}</button>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          {tab === "users" ? (
            <table className="data-table w-full min-w-[820px] text-left text-[12px]">
              <thead>
                <tr className="bg-paper-100/60">
                  <th className="table-head px-4 py-2.5">用户</th>
                  <th className="table-head px-4 py-2.5">城市 / 层级</th>
                  <th className="table-head px-4 py-2.5">生命周期</th>
                  <th className="table-head px-4 py-2.5">偏好 / 标签</th>
                  <th className="table-head px-4 py-2.5">活跃度</th>
                  <th className="table-head px-4 py-2.5">消费</th>
                  <th className="table-head px-4 py-2.5">触达</th>
                </tr>
              </thead>
              <tbody>
                {filteredUsers.map((user) => (
                  <tr key={user.id} className="cursor-pointer" onClick={() => setSelection({ kind: "user", item: user })}>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2.5">
                        <div className="flex h-8 w-8 items-center justify-center rounded-full bg-ink-900 text-[11px] text-paper-50">{initials(user.name_masked)}</div>
                        <div>
                          <p className="font-medium text-ink-800">{user.name_masked}</p>
                          <p className="font-mono text-[9px] text-ink-300">{user.id}</p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-ink-500">
                      {user.city || "—"}
                      <span className="ml-1 text-[10px] text-ink-300">{user.city_tier}</span>
                    </td>
                    <td className="px-4 py-3"><span className="tag">{user.lifecycle_stage}</span></td>
                    <td className="px-4 py-3">
                      <p className="text-[11px] text-ink-500">{user.preferred_categories.join(" / ")}</p>
                      <div className="mt-1 flex flex-wrap gap-1">
                        {user.tags.slice(0, 3).map((tag) => <span key={tag} className="tag">{tag}</span>)}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-14 rounded-full bg-ink-900/[0.07]">
                          <div className={`h-full rounded-full ${user.activity_score >= 70 ? "bg-moss-500" : user.activity_score >= 40 ? "bg-gold-400" : "bg-ink-300"}`} style={{ width: `${user.activity_score}%` }} />
                        </div>
                        <span className="text-[10px] text-ink-400">{user.activity_score}</span>
                      </div>
                    </td>
                    <td className="px-4 py-3 text-[11px] text-ink-500">
                      {fmtMoney(user.total_spend)}
                      <span className="ml-1 text-[10px] text-ink-300">{user.orders_count} 单</span>
                    </td>
                    <td className="px-4 py-3">
                      {user.consent_marketing ? (
                        <span className="inline-flex items-center gap-1 text-[10px] text-moss-600"><CheckCircle2 className="h-3 w-3" /> 已授权</span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-[10px] text-red-600"><ShieldAlert className="h-3 w-3" /> 未授权</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <table className="data-table w-full min-w-[820px] text-left text-[12px]">
              <thead>
                <tr className="bg-paper-100/60">
                  <th className="table-head px-4 py-2.5">商品</th>
                  <th className="table-head px-4 py-2.5">类目</th>
                  <th className="table-head px-4 py-2.5">价格</th>
                  <th className="table-head px-4 py-2.5">库存</th>
                  <th className="table-head px-4 py-2.5">评分 / 评论</th>
                  <th className="table-head px-4 py-2.5">目标人群</th>
                </tr>
              </thead>
              <tbody>
                {filteredProducts.map((product) => (
                  <tr key={product.id} className="cursor-pointer" onClick={() => setSelection({ kind: "product", item: product })}>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-2.5">
                        <span className="h-8 w-1 rounded-full" style={{ backgroundColor: product.accent || "#C9502C" }} />
                        <div>
                          <p className="font-medium text-ink-800">{product.title}</p>
                          <p className="text-[10px] text-ink-400">{product.brand} · {product.sub_category} · <span className="font-mono">{product.id}</span></p>
                        </div>
                      </div>
                    </td>
                    <td className="px-4 py-3"><span className="tag">{product.category}</span></td>
                    <td className="px-4 py-3">
                      <span className="font-display text-base text-clay-600">{fmtMoney(product.price)}</span>
                      <span className="ml-1 text-[10px] text-ink-300 line-through">{fmtMoney(product.original_price)}</span>
                    </td>
                    <td className="px-4 py-3 text-ink-500">{fmtNumber(product.stock)}</td>
                    <td className="px-4 py-3 text-ink-500">
                      <span className="font-medium text-ink-800">{product.rating}</span>
                      <span className="ml-1 text-[10px] text-ink-300">/ {fmtNumber(product.review_count)}</span>
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {product.target_audience.slice(0, 3).map((item) => <span key={item} className="tag">{item}</span>)}
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
        {((tab === "users" && filteredUsers.length === 0) || (tab === "products" && filteredProducts.length === 0)) && (
          <div className="p-4">
            <EmptyState title="没有匹配的数据" description="调整搜索或筛选条件，或导入新的 JSON。" />
          </div>
        )}
        <div className="border-t border-ink-900/[0.06] px-4 py-2.5 text-[10px] text-ink-400">
          当前显示 {tab === "users" ? filteredUsers.length : filteredProducts.length} 条。点击行查看详情；联系方式始终以脱敏形式展示。
        </div>
      </div>

      <Drawer
        open={selection !== null}
        onClose={() => setSelection(null)}
        title={selection?.kind === "user" ? "用户画像详情" : "商品详情"}
        subtitle={selection ? (selection.kind === "user" ? `${selection.item.id} · 联系方式已脱敏` : `${selection.item.id} · ${selection.item.sku}`) : ""}
        footer={
          selection ? (
            <div className="flex items-center justify-between">
              <CopyButton value={prettyJson(selection.item)} label="复制原始 JSON" />
              <button type="button" className="btn-ghost" onClick={() => setSelection(null)}>关闭</button>
            </div>
          ) : null
        }
      >
        {selection?.kind === "user" ? <UserDetail user={selection.item} /> : null}
        {selection?.kind === "product" ? <ProductDetail product={selection.item} /> : null}
      </Drawer>

      <Modal
        open={importOpen}
        onClose={() => setImportOpen(false)}
        title={importKind === "users" ? "批量导入用户 JSON" : "批量导入商品 JSON"}
        subtitle="支持单对象或数组。先「仅校验」检查 Schema，再导入。重复 ID 会被跳过并返回原因。"
        width="max-w-3xl"
        footer={
          <>
            <button type="button" className="btn-ghost" onClick={() => setImportOpen(false)}>关闭</button>
            <button type="button" className="btn-ghost" onClick={() => doImport(true)} disabled={importBusy}>仅校验</button>
            <button type="button" className="btn-primary" onClick={() => doImport(false)} disabled={importBusy}>
              {importBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileJson className="h-4 w-4" />}
              导入
            </button>
          </>
        }
      >
        <div className="mb-2 flex gap-1">
          {(
            [
              { key: "users" as const, label: "用户" },
              { key: "products" as const, label: "商品" },
            ]
          ).map((item) => (
            <button
              key={item.key}
              type="button"
              onClick={() => {
                setImportKind(item.key);
                setImportText(prettyJson(item.key === "users" ? USER_SAMPLE : PRODUCT_SAMPLE));
                setImportResult(null);
                setImportError("");
              }}
              className={`rounded-lg px-3 py-1.5 text-[11px] ${importKind === item.key ? "bg-ink-900 text-paper-50" : "bg-ink-900/[0.04] text-ink-500"}`}
            >
              {item.label}
            </button>
          ))}
        </div>
        <textarea className="input min-h-[320px] font-mono text-[11px]" value={importText} onChange={(event) => setImportText(event.target.value)} spellCheck={false} />
        {importError ? <div className="mt-3 rounded-lg bg-red-50 px-3 py-2 text-[11px] text-red-600">{importError}</div> : null}
        {importResult ? (
          <div className="mt-3 rounded-xl border border-ink-900/[0.07] bg-white/60 p-3 text-[11px]">
            <p className="font-medium text-ink-700">成功 {importResult.imported} 条 · 跳过 {importResult.skipped} 条</p>
            {importResult.errors.length ? (
              <ul className="mt-1.5 space-y-0.5 text-red-600">
                {importResult.errors.map((item, index) => <li key={index}>· {item}</li>)}
              </ul>
            ) : null}
            {importResult.preview.length ? (
              <pre className="mt-2 max-h-40 overflow-auto rounded-md bg-ink-900/[0.04] p-2 font-mono text-[10px] text-ink-500">{prettyJson(importResult.preview)}</pre>
            ) : null}
          </div>
        ) : null}
      </Modal>
    </div>
  );
}

function UserDetail({ user }: { user: UserProfile }) {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-ink-900 font-display text-lg text-paper-50">{initials(user.name_masked)}</div>
        <div className="flex-1">
          <p className="text-sm font-semibold text-ink-900">{user.name_masked}</p>
          <p className="text-[11px] text-ink-400">{user.gender} · {user.age} 岁 · {user.city} · {user.city_tier}</p>
        </div>
        <span className="font-display text-2xl text-ink-900">{user.activity_score}</span>
      </div>

      <div className="rounded-xl border border-ink-900/[0.06] bg-paper-50/70 p-3">
        <p className="text-[11px] leading-relaxed text-ink-600">{user.behavior_summary}</p>
        <div className="mt-2 flex flex-wrap gap-1">
          {user.tags.map((tag) => <span key={tag} className="tag">{tag}</span>)}
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 text-[11px]">
        {[
          ["生命周期", user.lifecycle_stage],
          ["价格带", user.price_band],
          ["历史订单", `${user.orders_count} 单`],
          ["累计消费", fmtMoney(user.total_spend)],
          ["平均客单", fmtMoney(user.avg_order_value)],
          ["最近活跃", `${user.last_active_days} 天前`],
          ["手机号", user.phone_masked],
          ["邮箱", user.email_masked],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg bg-ink-900/[0.03] px-2.5 py-1.5">
            <p className="text-[9px] text-ink-400">{label}</p>
            <p className="mt-0.5 font-medium text-ink-700">{value}</p>
          </div>
        ))}
      </div>

      <div>
        <p className="mb-1.5 text-[11px] font-medium text-ink-500">人口属性</p>
        <div className="flex flex-wrap gap-1">
          {Object.entries(user.demographics || {}).map(([key, value]) => (
            <span key={key} className="tag">{key}：{String(value)}</span>
          ))}
        </div>
      </div>

      <div>
        <p className="mb-1.5 text-[11px] font-medium text-ink-500">偏好类目</p>
        <div className="flex flex-wrap gap-1">
          {user.preferred_categories.map((item) => <span key={item} className="rounded bg-clay-50 px-2 py-0.5 text-[10px] text-clay-700">{item}</span>)}
        </div>
      </div>

      <div>
        <p className="mb-1.5 text-[11px] font-medium text-ink-500">最近订单（{user.orders.length}）</p>
        <div className="space-y-1.5">
          {user.orders.map((order: any, index: number) => (
            <div key={index} className="rounded-lg border border-ink-900/[0.06] bg-white/60 px-2.5 py-2 text-[11px]">
              <div className="flex justify-between">
                <span className="font-mono text-[10px] text-ink-400">{order.order_id}</span>
                <span className="font-medium text-ink-700">{fmtMoney(order.amount)}</span>
              </div>
              <p className="mt-0.5 text-[10px] text-ink-400">{order.date} · {order.channel} · {order.status}</p>
              <p className="mt-0.5 text-[10px] text-ink-500">{(order.items || []).map((item: any) => `${item.product_id} × ${item.qty}`).join("，")}</p>
            </div>
          ))}
        </div>
      </div>

      <div>
        <p className="mb-1.5 text-[11px] font-medium text-ink-500">历史评论（{user.reviews.length}）</p>
        <div className="space-y-1.5">
          {user.reviews.map((review: any, index: number) => (
            <div key={index} className="rounded-lg bg-ink-900/[0.03] px-2.5 py-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-ink-400">{review.product_id} · {review.rating} 星</span>
                <span className="text-[10px] text-ink-300">{review.date}</span>
              </div>
              <p className="mt-0.5 text-ink-600">{review.text}</p>
            </div>
          ))}
        </div>
      </div>

      <div className={`flex items-center gap-2 rounded-lg px-3 py-2 text-[11px] ${user.consent_marketing ? "bg-moss-500/[0.07] text-moss-600" : "bg-red-50 text-red-600"}`}>
        {user.consent_marketing ? <CheckCircle2 className="h-3.5 w-3.5" /> : <ShieldAlert className="h-3.5 w-3.5" />}
        {user.consent_marketing ? "已授权营销触达（仅模拟环境）" : "未授权营销触达，营销任务应排除该用户"}
      </div>
    </div>
  );
}

function ProductDetail({ product }: { product: Product }) {
  return (
    <div className="space-y-4">
      <div>
        <div className="flex items-start gap-3">
          <span className="mt-1 h-12 w-1.5 rounded-full" style={{ backgroundColor: product.accent || "#C9502C" }} />
          <div className="flex-1">
            <h3 className="font-display text-xl text-ink-900">{product.title}</h3>
            <p className="mt-0.5 text-[11px] text-ink-400">{product.brand} · {product.category} / {product.sub_category}</p>
            <div className="mt-1.5 flex items-baseline gap-2">
              <span className="font-display text-2xl text-clay-600">{fmtMoney(product.price)}</span>
              <span className="text-[11px] text-ink-300 line-through">{fmtMoney(product.original_price)}</span>
              {product.cost !== null ? <span className="text-[10px] text-ink-300">成本 {fmtMoney(product.cost)}</span> : null}
            </div>
          </div>
          <div className="text-right">
            <p className="font-display text-2xl text-ink-900">{product.rating}</p>
            <p className="text-[9px] text-ink-400">{fmtNumber(product.review_count)} 条评价</p>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-2 gap-2 text-[11px]">
        {[
          ["库存", fmtNumber(product.stock)],
          ["SKU", product.sku],
          ["目标人群", product.target_audience.join(" / ")],
          ["类目", product.category],
        ].map(([label, value]) => (
          <div key={label} className="rounded-lg bg-ink-900/[0.03] px-2.5 py-1.5">
            <p className="text-[9px] text-ink-400">{label}</p>
            <p className="mt-0.5 font-medium text-ink-700">{value}</p>
          </div>
        ))}
      </div>

      <div>
        <p className="mb-1.5 text-[11px] font-medium text-ink-500">核心卖点</p>
        <div className="flex flex-wrap gap-1.5">
          {product.selling_points.map((point) => (
            <span key={point} className="rounded-lg border border-clay-200 bg-clay-50 px-2 py-1 text-[10px] text-clay-700">{point}</span>
          ))}
        </div>
      </div>

      {Object.keys(product.attributes || {}).length ? (
        <div>
          <p className="mb-1.5 text-[11px] font-medium text-ink-500">商品属性</p>
          <div className="overflow-hidden rounded-lg border border-ink-900/[0.06]">
            {Object.entries(product.attributes).map(([key, value]) => (
              <div key={key} className="flex justify-between border-b border-ink-900/[0.05] px-2.5 py-1.5 text-[11px] last:border-0">
                <span className="text-ink-400">{key}</span>
                <span className="text-ink-700">{String(value)}</span>
              </div>
            ))}
          </div>
        </div>
      ) : null}

      <div className="rounded-xl border border-ink-900/[0.06] bg-paper-50/70 p-3">
        <p className="text-[10px] uppercase tracking-[0.12em] text-ink-400">评论摘要</p>
        <p className="mt-1 text-[12px] leading-relaxed text-ink-600">{product.comment_summary}</p>
      </div>

      <div>
        <p className="mb-1.5 text-[11px] font-medium text-ink-500">评论样本（{product.review_samples.length}）</p>
        <div className="space-y-1.5">
          {product.review_samples.map((review: any, index: number) => (
            <div key={index} className="rounded-lg bg-ink-900/[0.03] px-2.5 py-2 text-[11px]">
              <div className="flex justify-between">
                <span className="text-ink-400">{review.rating} 星 · {review.user || "匿名"}</span>
                <span className="text-[10px] text-ink-300">{review.date}</span>
              </div>
              <p className="mt-0.5 text-ink-600">{review.text}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
