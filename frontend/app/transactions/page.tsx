"use client";

import { useState } from "react";

import { AppShell } from "@/components/AppShell";
import { Card } from "@/components/Card";
import { formatAmount, formatDate } from "@/lib/format";
import { useTransactions, type TransactionFilters } from "@/lib/hooks";

const TYPES = ["", "income", "expense", "transfer", "fee"];
const STATUSES = ["", "pending", "posted", "failed", "reversed"];

function TransactionsContent() {
  const [filters, setFilters] = useState<TransactionFilters>({});
  const [search, setSearch] = useState("");
  const query = useTransactions(filters);
  const rows = query.data?.data ?? [];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Transactions</h1>

      <Card>
        <form
          className="flex flex-wrap items-end gap-4"
          onSubmit={(e) => {
            e.preventDefault();
            setFilters((f) => ({ ...f, search: search || undefined }));
          }}
        >
          <div>
            <label htmlFor="type" className="block text-sm font-medium text-slate-700">
              Type
            </label>
            <select
              id="type"
              className="mt-1 rounded border border-slate-300 px-3 py-2"
              value={filters.type ?? ""}
              onChange={(e) =>
                setFilters((f) => ({ ...f, type: e.target.value || undefined }))
              }
            >
              {TYPES.map((t) => (
                <option key={t} value={t}>
                  {t || "All"}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label
              htmlFor="status"
              className="block text-sm font-medium text-slate-700"
            >
              Status
            </label>
            <select
              id="status"
              className="mt-1 rounded border border-slate-300 px-3 py-2"
              value={filters.status ?? ""}
              onChange={(e) =>
                setFilters((f) => ({ ...f, status: e.target.value || undefined }))
              }
            >
              {STATUSES.map((s) => (
                <option key={s} value={s}>
                  {s || "All"}
                </option>
              ))}
            </select>
          </div>
          <div className="grow">
            <label
              htmlFor="search"
              className="block text-sm font-medium text-slate-700"
            >
              Search merchant / description
            </label>
            <input
              id="search"
              className="mt-1 w-full rounded border border-slate-300 px-3 py-2"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <button
            type="submit"
            className="rounded bg-brand-600 px-4 py-2 font-semibold text-white hover:bg-brand-700"
          >
            Apply
          </button>
        </form>
      </Card>

      <Card>
        {query.isLoading ? (
          <output aria-live="polite">Loading transactions…</output>
        ) : rows.length === 0 ? (
          <p className="text-slate-600">No transactions match your filters.</p>
        ) : (
          <table className="w-full text-left text-sm">
            <caption className="sr-only">Transaction history</caption>
            <thead>
              <tr className="border-b border-slate-200 text-slate-500">
                <th scope="col" className="py-2">
                  Date
                </th>
                <th scope="col" className="py-2">
                  Merchant
                </th>
                <th scope="col" className="py-2">
                  Type
                </th>
                <th scope="col" className="py-2">
                  Status
                </th>
                <th scope="col" className="py-2 text-right">
                  Amount
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((tx) => (
                <tr key={tx.id} className="border-b border-slate-100">
                  <td className="py-2">{formatDate(tx.occurred_at)}</td>
                  <td className="py-2">
                    {tx.merchant_name || tx.description || "—"}
                  </td>
                  <td className="py-2 capitalize">{tx.transaction_type}</td>
                  <td className="py-2 capitalize">{tx.status}</td>
                  <td className="py-2 text-right font-semibold">
                    {formatAmount(tx.amount, tx.currency)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

export default function TransactionsPage() {
  return (
    <AppShell>
      <TransactionsContent />
    </AppShell>
  );
}
