"use client";

import { CreditCard, Download, FileText, IndianRupee, MoreHorizontal, Pencil, Plus, Printer, RefreshCcw, RotateCcw, Ticket, TrendingUp, Undo2 } from "lucide-react";
import { useState } from "react";
import {
  Badge,
  Button,
  Card,
  Dialog,
  Drawer,
  EmptyState,
  Field,
  Input,
  KpiCard,
  Menu,
  PageHeader,
  Pagination,
  Progress,
  SearchInput,
  SegmentedControl,
  Select,
  Switch,
  Table,
  Td,
  Textarea,
  Th,
  Tr,
  useToast,
} from "@/components/ui";
import { type Coupon, COUPONS, type Payment, type PaymentStatus, PAYMENTS, type Plan } from "@/lib/mock/admin";
import { AdminGate, downloadCsv, FilterSelect, fmtDate, inr, SortHeader, StatusBadge, useCan, useTable } from "./common";

const PAY_STATUSES: PaymentStatus[] = ["Succeeded", "Pending", "Failed", "Refunded", "Partially refunded"];
const GST = 0.18;

/* -------------------------------- Payments -------------------------------- */

export function PaymentsAdmin() {
  return (
    <AdminGate permission="billing.view">
      <PaymentsInner />
    </AdminGate>
  );
}

type Row = Payment & { refunded?: number };

function PaymentsInner() {
  const toast = useToast();
  const canRefund = useCan("billing.refund");
  const [rows, setRows] = useState<Row[]>(PAYMENTS);
  const [invoice, setInvoice] = useState<Row | null>(null);
  const [refund, setRefund] = useState<Row | null>(null);
  const t = useTable(rows, { search: (p) => `${p.user} ${p.email} ${p.invoice} ${p.id} ${p.coupon ?? ""}`, pageSize: 12, initialSort: { key: "date", dir: "desc" } });

  const succeeded = rows.filter((p) => p.status === "Succeeded" || p.status === "Partially refunded");
  const gross = succeeded.reduce((a, p) => a + p.amount, 0);
  const refunded = rows.reduce((a, p) => a + (p.status === "Refunded" ? p.amount : (p.refunded ?? (p.status === "Partially refunded" ? Math.round(p.amount * 0.5) : 0))), 0);
  const failed = rows.filter((p) => p.status === "Failed").length;

  function applyRefund(p: Row, amount: number, reason: string) {
    const full = amount >= p.amount;
    setRows((all) => all.map((x) => (x.id === p.id ? { ...x, status: full ? "Refunded" : "Partially refunded", refunded: amount } : x)));
    setInvoice((i) => (i?.id === p.id ? { ...i, status: full ? "Refunded" : "Partially refunded", refunded: amount } : i));
    toast({ tone: "success", title: `Refund of ${inr(amount)} issued`, description: `${p.invoice} · ${reason || "No reason given"} · 5–7 working days to source` });
  }

  return (
    <>
      <PageHeader
        eyebrow="Business"
        title="Subscriptions & payments"
        description="Every charge, invoice and refund. Amounts include 18% GST."
        actions={
          <Button
            variant="secondary"
            onClick={() => {
              downloadCsv("payments.csv", t.filtered.map(({ invoice, id, user, email, plan, amount, status, method, date, coupon }) => ({ invoice, id, user, email, plan, amount, status, method, date, coupon })));
              toast({ title: "Export ready", description: `${t.filtered.length} payments` });
            }}
          >
            <Download className="h-4 w-4" /> Export
          </Button>
        }
      />
      <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard label="Collected (45 days)" value={inr(gross, true)} delta={6.1} icon={IndianRupee} />
        <KpiCard label="Refunded" value={inr(refunded, true)} delta={-0.4} invert icon={Undo2} />
        <KpiCard label="Failed payments" value={failed} delta={-8} invert hint="auto-retried after 24h" icon={RefreshCcw} />
        <KpiCard label="Active subscriptions" value="9,126" delta={4.9} icon={TrendingUp} />
      </div>
      <Card className="p-0">
        <div className="flex flex-col gap-3 border-b border-border p-4 xl:flex-row xl:items-center">
          <SearchInput value={t.query} onChange={t.setQuery} placeholder="Search name, email, invoice or coupon" className="xl:w-80" />
          <div className="grid grid-cols-2 gap-2 sm:flex">
            <FilterSelect label="Status" value={t.filters.status} onChange={(v) => t.setFilter("status", v)} options={["All", ...PAY_STATUSES]} />
            <FilterSelect label="Plan" value={t.filters.plan} onChange={(v) => t.setFilter("plan", v)} options={["All", "Pro Monthly", "Pro Annual", "Institution"]} />
          </div>
          {(t.query || Object.values(t.filters).some((v) => v && v !== "All")) && (
            <Button variant="ghost" size="sm" onClick={t.clearFilters} className="xl:ml-auto">
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          )}
        </div>
        {t.filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState icon={CreditCard} title="No payments match" />
          </div>
        ) : (
          <Table>
            <thead>
              <tr>
                <SortHeader<Row> label="Invoice" column="invoice" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<Row> label="Customer" column="user" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<Row> label="Plan" column="plan" sort={t.sort} onSort={t.toggleSort} className="hidden md:table-cell" />
                <SortHeader<Row> label="Amount" column="amount" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<Row> label="Status" column="status" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<Row> label="Method" column="method" sort={t.sort} onSort={t.toggleSort} className="hidden xl:table-cell" />
                <SortHeader<Row> label="Date" column="date" sort={t.sort} onSort={t.toggleSort} className="hidden sm:table-cell" />
                <th className="border-b border-border bg-surface-muted/60 px-4 py-2.5">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {t.pageRows.map((p) => (
                <Tr key={p.id} className="cursor-pointer" onClick={() => setInvoice(p)}>
                  <Td className="whitespace-nowrap font-mono text-xs">{p.invoice}</Td>
                  <Td>
                    <p className="max-w-48 truncate font-medium">{p.user}</p>
                    <p className="max-w-48 truncate text-xs text-muted">{p.email}</p>
                  </Td>
                  <Td className="hidden whitespace-nowrap md:table-cell">
                    {p.plan}
                    {p.coupon && (
                      <Badge tone="accent" className="ml-1.5">
                        {p.coupon}
                      </Badge>
                    )}
                  </Td>
                  <Td className="whitespace-nowrap font-medium tnum">{inr(p.amount)}</Td>
                  <Td>
                    <StatusBadge status={p.status} />
                  </Td>
                  <Td className="hidden whitespace-nowrap text-muted xl:table-cell">{p.method}</Td>
                  <Td className="hidden whitespace-nowrap text-muted sm:table-cell">{fmtDate(p.date)}</Td>
                  <Td onClick={(e) => e.stopPropagation()} className="text-right">
                    <Menu
                      label={`Actions for ${p.invoice}`}
                      width="w-48"
                      trigger={(pr) => (
                        <button {...pr} type="button" className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                      )}
                      items={[
                        { label: "View invoice", icon: FileText, onSelect: () => setInvoice(p) },
                        { label: "Email receipt", onSelect: () => toast({ title: "Receipt emailed", description: p.email }) },
                        ...(p.status === "Failed" ? [{ label: "Retry charge", icon: RefreshCcw, onSelect: () => { setRows((all) => all.map((x) => (x.id === p.id ? { ...x, status: "Pending" as const } : x))); toast({ title: "Retry scheduled", description: p.invoice }); } }] : []),
                        { separator: true },
                        { label: "Issue refund", icon: Undo2, tone: "danger" as const, disabled: !canRefund || p.status === "Refunded" || p.status === "Failed" || p.status === "Pending", onSelect: () => setRefund(p) },
                      ]}
                    />
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        )}
        <div className="border-t border-border p-4">
          <Pagination page={t.page} pageCount={t.pageCount} onChange={t.setPage} total={t.filtered.length} pageSize={t.pageSize} />
        </div>
      </Card>

      <InvoiceDrawer p={invoice} onClose={() => setInvoice(null)} onRefund={canRefund ? (p) => setRefund(p) : undefined} />
      <RefundDialog p={refund} onClose={() => setRefund(null)} onConfirm={applyRefund} />
    </>
  );
}

function InvoiceDrawer({ p, onClose, onRefund }: { p: Row | null; onClose: () => void; onRefund?: (p: Row) => void }) {
  const toast = useToast();
  const base = p ? Math.round(p.amount / (1 + GST)) : 0;
  const tax = p ? p.amount - base : 0;
  return (
    <Drawer
      open={!!p}
      onClose={onClose}
      width="lg"
      title={p?.invoice ?? ""}
      description={p ? <StatusBadge status={p.status} /> : undefined}
      footer={
        p && (
          <>
            <Button variant="secondary" onClick={() => { window.print(); }}>
              <Printer className="h-4 w-4" /> Print
            </Button>
            <Button variant="secondary" onClick={() => toast({ title: "Invoice emailed", description: p.email })}>
              Email invoice
            </Button>
            {onRefund && (p.status === "Succeeded" || p.status === "Partially refunded") && (
              <Button variant="danger" onClick={() => onRefund(p)}>
                <Undo2 className="h-4 w-4" /> Refund
              </Button>
            )}
          </>
        )
      }
    >
      {p && (
        <div className="space-y-5 text-sm">
          <div className="flex items-start justify-between">
            <div>
              {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
              <img src="/brand/logo-primary.png" alt="PrepForge AI" className="h-7 w-auto dark:hidden" />
              {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
              <img src="/brand/logo-white.png" alt="PrepForge AI" className="hidden h-7 w-auto dark:block" />
              <p className="mt-2 text-xs text-muted">PrepForge Learning Pvt. Ltd. · GSTIN 27AABCP0000X1Z0 (demo)</p>
            </div>
            <div className="text-right text-xs text-muted">
              <p>Issued {fmtDate(p.date)}</p>
              <p className="font-mono">{p.id}</p>
            </div>
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted">Billed to</p>
              <p className="mt-1 font-medium">{p.user}</p>
              <p className="text-muted">{p.email}</p>
            </div>
            <div>
              <p className="text-xs font-medium uppercase tracking-wide text-muted">Payment method</p>
              <p className="mt-1">{p.method}</p>
            </div>
          </div>
          <table className="w-full">
            <tbody className="divide-y divide-border">
              <tr>
                <td className="py-2">PrepForge AI — {p.plan}</td>
                <td className="py-2 text-right tnum">{inr(base)}</td>
              </tr>
              {p.coupon && (
                <tr>
                  <td className="py-2 text-muted">Coupon {p.coupon} (applied)</td>
                  <td className="py-2 text-right text-muted">incl.</td>
                </tr>
              )}
              <tr>
                <td className="py-2 text-muted">GST (18%)</td>
                <td className="py-2 text-right tnum">{inr(tax)}</td>
              </tr>
              <tr className="font-semibold">
                <td className="py-2">Total paid</td>
                <td className="py-2 text-right tnum">{inr(p.amount)}</td>
              </tr>
              {(p.status === "Refunded" || p.status === "Partially refunded") && (
                <tr className="text-danger">
                  <td className="py-2">Refunded</td>
                  <td className="py-2 text-right tnum">−{inr(p.status === "Refunded" ? p.amount : (p.refunded ?? Math.round(p.amount * 0.5)))}</td>
                </tr>
              )}
            </tbody>
          </table>
          <div>
            <p className="text-xs font-medium uppercase tracking-wide text-muted">Timeline</p>
            <ol className="mt-2 space-y-2 border-l border-border pl-4">
              <li>
                <p>Checkout started</p>
                <p className="text-xs text-muted">{fmtDate(p.date)}</p>
              </li>
              <li>
                <p>{p.status === "Failed" ? "Payment failed — bank declined (insufficient funds)" : p.status === "Pending" ? "Awaiting bank confirmation" : "Payment captured"}</p>
                <p className="text-xs text-muted">{fmtDate(p.date)}</p>
              </li>
              {(p.status === "Refunded" || p.status === "Partially refunded") && (
                <li>
                  <p>Refund processed</p>
                  <p className="text-xs text-muted">Source account credited in 5–7 working days</p>
                </li>
              )}
            </ol>
          </div>
        </div>
      )}
    </Drawer>
  );
}

function RefundDialog({ p, onClose, onConfirm }: { p: Row | null; onClose: () => void; onConfirm: (p: Row, amount: number, reason: string) => void }) {
  const [kind, setKind] = useState<"full" | "partial">("full");
  const [amount, setAmount] = useState(0);
  const [reason, setReason] = useState("Duplicate charge");
  const [note, setNote] = useState("");
  const [prev, setPrev] = useState(p);
  if (p !== prev) {
    setPrev(p);
    setKind("full");
    setAmount(p ? Math.round(p.amount / 2) : 0);
    setNote("");
  }
  const value = kind === "full" ? (p?.amount ?? 0) : amount;
  const invalid = !p || value <= 0 || value > p.amount;
  return (
    <Dialog
      open={!!p}
      onClose={onClose}
      title={`Refund ${p?.invoice}`}
      description={p ? `${p.user} paid ${inr(p.amount)} for ${p.plan}.` : undefined}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button
            variant="danger"
            disabled={invalid}
            onClick={() => {
              if (!p) return;
              onConfirm(p, value, `${reason}${note ? ` — ${note}` : ""}`);
              onClose();
            }}
          >
            Refund {inr(value)}
          </Button>
        </>
      }
    >
      <div className="space-y-4">
        <SegmentedControl
          label="Refund type"
          value={kind}
          onChange={setKind}
          options={[
            { value: "full", label: "Full refund" },
            { value: "partial", label: "Partial" },
          ]}
        />
        {kind === "partial" && (
          <Field label="Amount (₹)" htmlFor="rf-amt" hint={p ? `Up to ${inr(p.amount)}` : undefined}>
            <Input id="rf-amt" type="number" min={1} max={p?.amount} value={amount} onChange={(e) => setAmount(Number(e.target.value))} />
          </Field>
        )}
        <Field label="Reason" htmlFor="rf-reason">
          <Select id="rf-reason" value={reason} onChange={(e) => setReason(e.target.value)}>
            <option>Duplicate charge</option>
            <option>Requested by customer</option>
            <option>Service issue</option>
            <option>Fraudulent</option>
          </Select>
        </Field>
        <Field label="Internal note" htmlFor="rf-note">
          <Textarea id="rf-note" rows={2} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Optional — visible to admins only" />
        </Field>
        <p className="rounded-lg bg-warning-soft px-3 py-2 text-xs">Refunds can&apos;t be reversed. {kind === "full" ? "The subscription will be cancelled at the end of the current period." : "The subscription stays active."}</p>
      </div>
    </Dialog>
  );
}

/* --------------------------------- Coupons --------------------------------- */

const PLANS: Plan[] = ["Pro Monthly", "Pro Annual", "Institution"];

export function CouponsAdmin() {
  return (
    <AdminGate permission="billing.view">
      <CouponsInner />
    </AdminGate>
  );
}

function CouponsInner() {
  const toast = useToast();
  const canEdit = useCan("billing.refund");
  const [coupons, setCoupons] = useState<Coupon[]>(COUPONS);
  const [editing, setEditing] = useState<Coupon | null>(null);
  const [query, setQuery] = useState("");
  const list = coupons.filter((c) => `${c.code} ${c.description}`.toLowerCase().includes(query.toLowerCase()));
  const expired = (c: Coupon) => c.expires < "2026-12-04";

  return (
    <>
      <PageHeader
        eyebrow="Business"
        title="Coupons"
        description="Discount codes for launches, partners and referrals."
        actions={
          canEdit && (
            <Button onClick={() => setEditing({ id: `c-${Date.now()}`, code: "", description: "", type: "Percent", value: 10, redemptions: 0, limit: 1000, expires: "2027-03-31", active: true, plans: ["Pro Monthly", "Pro Annual"] })}>
              <Plus className="h-4 w-4" /> New coupon
            </Button>
          )
        }
      />
      <SearchInput value={query} onChange={setQuery} placeholder="Search coupons" className="mb-4 sm:w-72" />
      {!list.length ? (
        <EmptyState icon={Ticket} title="No coupons match" />
      ) : (
        <Card className="p-0">
          <Table>
            <thead>
              <tr>
                <Th>Code</Th>
                <Th>Discount</Th>
                <Th className="hidden md:table-cell">Plans</Th>
                <Th>Redemptions</Th>
                <Th className="hidden sm:table-cell">Expires</Th>
                <Th>Active</Th>
                <Th>
                  <span className="sr-only">Actions</span>
                </Th>
              </tr>
            </thead>
            <tbody>
              {list.map((c) => (
                <Tr key={c.id}>
                  <Td>
                    <p className="font-mono font-semibold">{c.code}</p>
                    <p className="text-xs text-muted">{c.description}</p>
                  </Td>
                  <Td className="whitespace-nowrap tnum">{c.type === "Percent" ? `${c.value}% off` : `${inr(c.value)} off`}</Td>
                  <Td className="hidden md:table-cell">
                    <div className="flex flex-wrap gap-1">
                      {c.plans.map((p) => (
                        <Badge key={p}>{p}</Badge>
                      ))}
                    </div>
                  </Td>
                  <Td className="min-w-36">
                    <p className="text-sm tnum">
                      {c.redemptions.toLocaleString("en-IN")}
                      <span className="text-muted"> / {c.limit ? c.limit.toLocaleString("en-IN") : "∞"}</span>
                    </p>
                    {c.limit && <Progress value={(c.redemptions / c.limit) * 100} className="mt-1" label={`${c.code} usage`} tone={c.redemptions >= c.limit ? "warning" : "primary"} />}
                  </Td>
                  <Td className="hidden whitespace-nowrap sm:table-cell">
                    <span className={expired(c) ? "text-danger" : "text-muted"}>{fmtDate(c.expires)}</span>
                    {expired(c) && <span className="block text-xs text-danger">Expired</span>}
                  </Td>
                  <Td>
                    <Switch
                      label={`${c.code} active`}
                      checked={c.active && !expired(c)}
                      disabled={!canEdit || expired(c)}
                      onChange={(v) => {
                        setCoupons((all) => all.map((x) => (x.id === c.id ? { ...x, active: v } : x)));
                        toast({ title: `${c.code} ${v ? "activated" : "paused"}` });
                      }}
                    />
                  </Td>
                  <Td className="text-right">
                    <Menu
                      label={`Actions for ${c.code}`}
                      width="w-44"
                      trigger={(p) => (
                        <button {...p} type="button" className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                      )}
                      items={[
                        { label: "Edit", icon: Pencil, disabled: !canEdit, onSelect: () => setEditing(c) },
                        { label: "Copy code", onSelect: () => { void navigator.clipboard?.writeText(c.code); toast({ title: "Copied", description: c.code }); } },
                        { separator: true },
                        { label: "Delete", tone: "danger", disabled: !canEdit || c.redemptions > 0, onSelect: () => { setCoupons((all) => all.filter((x) => x.id !== c.id)); toast({ title: "Coupon deleted" }); } },
                      ]}
                    />
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        </Card>
      )}
      <CouponDialog
        coupon={editing}
        onClose={() => setEditing(null)}
        existing={coupons}
        onSave={(c) => {
          const exists = coupons.some((x) => x.id === c.id);
          setCoupons((all) => (exists ? all.map((x) => (x.id === c.id ? c : x)) : [c, ...all]));
          toast({ title: exists ? "Coupon updated" : "Coupon created", description: c.code });
          setEditing(null);
        }}
      />
    </>
  );
}

function CouponDialog({ coupon, onClose, onSave, existing }: { coupon: Coupon | null; onClose: () => void; onSave: (c: Coupon) => void; existing: Coupon[] }) {
  const [c, setC] = useState(coupon);
  const [prev, setPrev] = useState(coupon);
  const [error, setError] = useState<string | null>(null);
  if (coupon !== prev) {
    setPrev(coupon);
    setC(coupon);
    setError(null);
  }
  const isNew = !!coupon && !existing.some((x) => x.id === coupon.id);
  function submit() {
    if (!c) return;
    if (!/^[A-Z0-9-]{4,16}$/.test(c.code)) return setError("Code must be 4–16 characters: A–Z, 0–9 or hyphen.");
    if (existing.some((x) => x.code === c.code && x.id !== c.id)) return setError("That code already exists.");
    if (c.type === "Percent" && (c.value <= 0 || c.value > 90)) return setError("Percent discounts must be between 1 and 90.");
    if (!c.plans.length) return setError("Pick at least one plan.");
    onSave(c);
  }
  return (
    <Dialog
      open={!!coupon}
      onClose={onClose}
      title={isNew ? "New coupon" : `Edit ${coupon?.code}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={submit}>{isNew ? "Create coupon" : "Save"}</Button>
        </>
      }
    >
      {c && (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Code" htmlFor="cp-code">
            <Input id="cp-code" value={c.code} onChange={(e) => setC({ ...c, code: e.target.value.toUpperCase().replace(/\s/g, "") })} className="font-mono" data-autofocus />
          </Field>
          <Field label="Expires" htmlFor="cp-exp">
            <Input id="cp-exp" type="date" value={c.expires} onChange={(e) => setC({ ...c, expires: e.target.value })} />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Description" htmlFor="cp-desc">
              <Input id="cp-desc" value={c.description} onChange={(e) => setC({ ...c, description: e.target.value })} />
            </Field>
          </div>
          <Field label="Discount type" htmlFor="cp-type">
            <Select id="cp-type" value={c.type} onChange={(e) => setC({ ...c, type: e.target.value as Coupon["type"] })}>
              <option value="Percent">Percent off</option>
              <option value="Flat">Flat ₹ off</option>
            </Select>
          </Field>
          <Field label={c.type === "Percent" ? "Percent" : "Amount (₹)"} htmlFor="cp-val">
            <Input id="cp-val" type="number" min={1} value={c.value} onChange={(e) => setC({ ...c, value: Number(e.target.value) })} />
          </Field>
          <Field label="Redemption limit" htmlFor="cp-limit" hint="Leave empty for unlimited">
            <Input id="cp-limit" type="number" min={1} value={c.limit ?? ""} onChange={(e) => setC({ ...c, limit: e.target.value ? Number(e.target.value) : null })} />
          </Field>
          <fieldset>
            <legend className="mb-1.5 text-sm font-medium">Applies to</legend>
            <div className="space-y-1.5">
              {PLANS.map((p) => (
                <label key={p} className="flex items-center gap-2 text-sm">
                  <input type="checkbox" className="h-4 w-4 accent-[var(--primary)]" checked={c.plans.includes(p)} onChange={(e) => setC({ ...c, plans: e.target.checked ? [...c.plans, p] : c.plans.filter((x) => x !== p) })} />
                  {p}
                </label>
              ))}
            </div>
          </fieldset>
          {error && <p className="text-sm text-danger sm:col-span-2">{error}</p>}
        </div>
      )}
    </Dialog>
  );
}
