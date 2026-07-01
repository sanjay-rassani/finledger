"use client";

import { useQueries } from "@tanstack/react-query";

import { AppShell } from "@/components/AppShell";
import { Card, Stat } from "@/components/Card";
import { api } from "@/lib/api";
import { formatAmount, formatDate, formatMoney } from "@/lib/format";
import { useAccounts, useGoals, useMe, useTransactions } from "@/lib/hooks";
import type { Account, ExchangeRate } from "@/lib/types";

function uniqueCurrencies(accounts: Account[], target: string): string[] {
  return Array.from(
    new Set(accounts.map((a) => a.balance.currency).filter((c) => c !== target)),
  );
}

function useNetWorth(accounts: Account[], target: string) {
  const currencies = uniqueCurrencies(accounts, target);
  const rateQueries = useQueries({
    queries: currencies.map((base) => ({
      queryKey: ["rate", base, target],
      queryFn: () =>
        api<ExchangeRate>(`/exchange-rates/latest/?base=${base}&quote=${target}`),
      retry: false,
    })),
  });

  const rates: Record<string, number> = { [target]: 1 };
  let resolved = true;
  currencies.forEach((base, i) => {
    const q = rateQueries[i];
    if (q.data) rates[base] = Number(q.data.rate);
    else if (q.isError) rates[base] = NaN;
    else resolved = false;
  });

  let total = 0;
  let complete = resolved;
  for (const account of accounts) {
    const rate = rates[account.balance.currency];
    if (rate === undefined || Number.isNaN(rate)) {
      complete = false;
      continue;
    }
    total += Number(account.balance.amount) * rate;
  }
  return { total, complete };
}

function DashboardContent() {
  const { data: me } = useMe();
  const target = me?.display_currency ?? "USD";
  const accountsQuery = useAccounts();
  const goalsQuery = useGoals();
  const txQuery = useTransactions();

  const accounts = accountsQuery.data?.data ?? [];
  const goals = goalsQuery.data?.data ?? [];
  const transactions = (txQuery.data?.data ?? []).slice(0, 5);
  const { total, complete } = useNetWorth(accounts, target);

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <dl>
            <Stat
              label={`Net worth (${target})`}
              value={complete ? formatAmount(String(total), target) : "Calculating…"}
            />
          </dl>
        </Card>
        <Card>
          <dl>
            <Stat label="Accounts" value={String(accounts.length)} />
          </dl>
        </Card>
        <Card>
          <dl>
            <Stat label="Active goals" value={String(goals.length)} />
          </dl>
        </Card>
      </div>

      <Card title="Cash balances">
        {accounts.length === 0 ? (
          <p className="text-slate-600">No accounts yet.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {accounts.map((account) => (
              <li key={account.id} className="flex justify-between py-2">
                <span className="capitalize text-slate-700">
                  {account.account_type} · {account.currency}
                </span>
                <span className="font-semibold">{formatMoney(account.balance)}</span>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <div className="grid gap-6 md:grid-cols-2">
        <Card title="Goals">
          {goals.length === 0 ? (
            <p className="text-slate-600">No goals yet.</p>
          ) : (
            <ul className="space-y-4">
              {goals.map((goal) => {
                const pct = Math.min(100, Math.round(Number(goal.progress) * 100));
                return (
                  <li key={goal.id}>
                    <div className="flex justify-between text-sm">
                      <span className="font-medium">{goal.name}</span>
                      <span className="text-slate-600">{pct}%</span>
                    </div>
                    <div
                      role="progressbar"
                      aria-valuenow={pct}
                      aria-valuemin={0}
                      aria-valuemax={100}
                      aria-label={`${goal.name} progress`}
                      className="mt-1 h-2 w-full rounded bg-slate-200"
                    >
                      <div
                        className="h-2 rounded bg-brand-600"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <Card title="Recent activity">
          {transactions.length === 0 ? (
            <p className="text-slate-600">No transactions yet.</p>
          ) : (
            <ul className="divide-y divide-slate-100">
              {transactions.map((tx) => (
                <li key={tx.id} className="flex justify-between py-2">
                  <span className="text-slate-700">
                    {tx.merchant_name || tx.description || tx.transaction_type}
                    <span className="block text-xs text-slate-500">
                      {formatDate(tx.occurred_at)}
                    </span>
                  </span>
                  <span className="font-semibold">
                    {formatAmount(tx.amount, tx.currency)}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <AppShell>
      <DashboardContent />
    </AppShell>
  );
}
