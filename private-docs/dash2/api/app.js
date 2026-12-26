// dash2: cost and usage reports. One shared login (DASH_USER / DASH_PASSWORD env vars).
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");

const ROOT = path.join(__dirname, "..");
const PERIODS = ["daily", "weekly", "monthly", "quarterly", "annual"];

function parseCsv(text) {
  const rows = [];
  let row = [], cell = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) {
      if (c === '"' && text[i + 1] === '"') { cell += '"'; i++; }
      else if (c === '"') q = false;
      else cell += c;
    } else if (c === '"') q = true;
    else if (c === ",") { row.push(cell); cell = ""; }
    else if (c === "\n" || c === "\r") {
      if (c === "\r" && text[i + 1] === "\n") i++;
      row.push(cell); cell = "";
      if (row.some((x) => x !== "")) rows.push(row);
      row = [];
    } else cell += c;
  }
  row.push(cell);
  if (row.some((x) => x !== "")) rows.push(row);
  const head = rows.shift() || [];
  return rows.map((r) => Object.fromEntries(head.map((h, i) => [h.trim(), (r[i] || "").trim()])));
}

function toCsv(rows, cols) {
  const esc = (v) => {
    const s = v === null || v === undefined ? "" : String(v);
    return /[",\n\r]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  };
  return [cols.join(",")].concat(rows.map((r) => cols.map((c) => esc(r[c])).join(","))).join("\n") + "\n";
}

const num = (v) => (v === "" || v === undefined || v === null || isNaN(Number(v)) ? null : Number(v));

function isoWeek(d) {
  const t = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()));
  const day = t.getUTCDay() || 7;
  t.setUTCDate(t.getUTCDate() + 4 - day);
  const y = t.getUTCFullYear();
  const w = Math.ceil(((t - Date.UTC(y, 0, 1)) / 86400000 + 1) / 7);
  return `${y}-W${String(w).padStart(2, "0")}`;
}

function periodKey(dateStr, period) {
  const d = new Date(dateStr + "T00:00:00Z");
  if (isNaN(d)) return null;
  const y = d.getUTCFullYear(), m = d.getUTCMonth() + 1;
  if (period === "daily") return dateStr;
  if (period === "weekly") return isoWeek(d);
  if (period === "monthly") return `${y}-${String(m).padStart(2, "0")}`;
  if (period === "quarterly") return `${y}-Q${Math.ceil(m / 3)}`;
  return String(y);
}

function load() {
  const subs = parseCsv(fs.readFileSync(path.join(ROOT, "data/subscriptions.csv"), "utf8")).map((s) => ({
    ...s,
    amount: num(s.amount_usd),
    quota: num(s.included_quota),
  }));
  const usage = parseCsv(fs.readFileSync(path.join(ROOT, "data/usage.csv"), "utf8"))
    .map((u) => ({ ...u, units: num(u.units) || 0, cost: num(u.cost_usd) || 0 }))
    .filter((u) => periodKey(u.date, "daily"));
  return { subs, usage };
}

function monthlyEquivalent(s) {
  if (s.amount === null) return null;
  if (s.billing_period === "monthly") return s.amount;
  if (s.billing_period === "annual") return s.amount / 12;
  return 0;
}

function aggregate(usage, period) {
  const map = new Map();
  for (const u of usage) {
    const key = periodKey(u.date, period);
    const id = `${key}|${u.vendor}|${u.metric}`;
    const cur = map.get(id) || { period: key, vendor: u.vendor, metric: u.metric, units: 0, cost_usd: 0 };
    cur.units += u.units;
    cur.cost_usd += u.cost;
    map.set(id, cur);
  }
  return [...map.values()]
    .map((r) => ({ ...r, cost_usd: Math.round(r.cost_usd * 100) / 100 }))
    .sort((a, b) => (a.period < b.period ? 1 : a.period > b.period ? -1 : a.vendor.localeCompare(b.vendor)));
}

function months(usage, now) {
  const set = new Set([periodKey(now.toISOString().slice(0, 10), "monthly")]);
  usage.forEach((u) => set.add(periodKey(u.date, "monthly")));
  return [...set].sort();
}

function summary() {
  const { subs, usage } = load();
  const now = new Date();
  const ms = months(usage, now);
  const thisMonth = ms[ms.length - 1];
  const cats = [...new Set(subs.map((s) => s.category).concat(usage.map(() => "Usage")))].filter(Boolean);
  const catOf = Object.fromEntries(subs.map((s) => [s.vendor, s.category]));

  // Statement view: accrual expense and cash by month and category.
  const statement = [];
  for (const m of ms) {
    const [y, mo] = m.split("-").map(Number);
    for (const s of subs) {
      const me = monthlyEquivalent(s);
      if (me === null || me === 0) continue;
      const cash =
        s.billing_period === "annual"
          ? s.renewal_date && Number(s.renewal_date.slice(5, 7)) === mo ? s.amount : 0
          : s.amount;
      statement.push({ month: m, vendor: s.vendor, category: s.category, type: "static", expense: me, cash });
    }
    for (const u of usage.filter((x) => periodKey(x.date, "monthly") === m)) {
      statement.push({ month: m, vendor: u.vendor, category: catOf[u.vendor] || "Usage", type: "usage", expense: u.cost, cash: u.cost });
    }
    void y;
  }
  const staticMonthly = subs.reduce((a, s) => a + (monthlyEquivalent(s) || 0), 0);
  const unconfirmed = subs.filter((s) => s.status !== "confirmed" || s.amount === null && s.billing_period !== "usage" && s.billing_period !== "none");
  const monthUsage = usage.filter((u) => periodKey(u.date, "monthly") === thisMonth);

  // DevOps view per vendor.
  const devops = [...new Set(subs.map((s) => s.vendor).concat(usage.map((u) => u.vendor)))].map((vendor) => {
    const s = subs.find((x) => x.vendor === vendor) || {};
    const mu = monthUsage.filter((u) => u.vendor === vendor);
    const units = mu.reduce((a, u) => a + u.units, 0);
    const cost = mu.reduce((a, u) => a + u.cost, 0);
    return {
      vendor,
      plan_level: s.plan_level || "",
      status: s.status || "untracked",
      static_monthly_usd: monthlyEquivalent(s),
      month_units: units,
      month_usage_cost_usd: Math.round(cost * 100) / 100,
      cost_per_unit: units ? Math.round((cost / units) * 1e6) / 1e6 : null,
      quota: s.quota ?? null,
      quota_unit: s.quota_unit || "",
      utilization_pct: s.quota ? Math.round((units / s.quota) * 1000) / 10 : null,
    };
  });

  // Prepaid: annual plans paid in advance, remaining months to next renewal.
  const prepaid = subs
    .filter((s) => s.billing_period === "annual" && s.amount && s.renewal_date)
    .map((s) => {
      const left = Math.max(0, (new Date(s.renewal_date) - now) / (365.25 * 86400000 / 12));
      return { vendor: s.vendor, amount: s.amount, months_left: Math.round(left * 10) / 10, prepaid_remaining_usd: Math.round((s.amount * Math.min(left, 12)) / 12 * 100) / 100 };
    });

  return {
    generated_at: now.toISOString(),
    this_month: thisMonth,
    categories: cats,
    subscriptions: subs,
    statement,
    devops,
    prepaid,
    kpis: {
      static_monthly_usd: Math.round(staticMonthly * 100) / 100,
      static_annual_usd: Math.round(staticMonthly * 12 * 100) / 100,
      month_usage_usd: Math.round(monthUsage.reduce((a, u) => a + u.cost, 0) * 100) / 100,
      unconfirmed_count: unconfirmed.length,
      usage_rows: usage.length,
    },
    usage: Object.fromEntries(PERIODS.map((p) => [p, aggregate(usage, p)])),
  };
}

function authorized(req) {
  const user = process.env.DASH_USER, pass = process.env.DASH_PASSWORD;
  if (!user || !pass) return null; // not configured: fail closed
  const h = req.headers.authorization || "";
  if (!h.startsWith("Basic ")) return false;
  const given = Buffer.from(h.slice(6), "base64").toString("utf8");
  const want = `${user}:${pass}`;
  const a = crypto.createHash("sha256").update(given).digest();
  const b = crypto.createHash("sha256").update(want).digest();
  return crypto.timingSafeEqual(a, b);
}

module.exports = (req, res) => {
  const ok = authorized(req);
  if (ok === null) { res.statusCode = 503; return res.end("Dashboard login is not configured."); }
  if (!ok) {
    res.statusCode = 401;
    res.setHeader("WWW-Authenticate", 'Basic realm="dash2", charset="UTF-8"');
    return res.end("Login required.");
  }
  const url = new URL(req.url, "http://x");
  const p = (url.searchParams.get("path") || url.pathname).replace(/^\/+/, "").replace(/^api\/app\/?/, "");
  try {
    if (p === "" || p === "index.html") {
      res.setHeader("Content-Type", "text/html; charset=utf-8");
      return res.end(fs.readFileSync(path.join(ROOT, "public/index.html")));
    }
    if (p === "chart.js") {
      res.setHeader("Content-Type", "application/javascript; charset=utf-8");
      return res.end(fs.readFileSync(path.join(ROOT, "node_modules/chart.js/dist/chart.umd.js")));
    }
    if (p === "summary.json") {
      res.setHeader("Content-Type", "application/json");
      return res.end(JSON.stringify(summary()));
    }
    const dl = (name, body) => {
      res.setHeader("Content-Type", "text/csv; charset=utf-8");
      res.setHeader("Content-Disposition", `attachment; filename="${name}"`);
      return res.end(body);
    };
    if (p === "csv/subscriptions.csv") {
      const { subs } = load();
      return dl("subscriptions.csv", toCsv(subs, ["vendor", "service", "category", "plan_level", "billing_period", "amount_usd", "included_quota", "quota_unit", "renewal_date", "status", "owner", "notes"]));
    }
    if (p === "csv/usage-raw.csv") {
      const { usage } = load();
      return dl("usage-raw.csv", toCsv(usage, ["date", "vendor", "service", "metric", "units", "cost_usd", "source"]));
    }
    if (p === "csv/statement.csv") {
      return dl("statement.csv", toCsv(summary().statement, ["month", "vendor", "category", "type", "expense", "cash"]));
    }
    const m = p.match(/^csv\/usage-(daily|weekly|monthly|quarterly|annual)\.csv$/);
    if (m) {
      const { usage } = load();
      return dl(`usage-${m[1]}.csv`, toCsv(aggregate(usage, m[1]), ["period", "vendor", "metric", "units", "cost_usd"]));
    }
    res.statusCode = 404;
    return res.end("Not found.");
  } catch (e) {
    res.statusCode = 500;
    return res.end("Error: " + e.message);
  }
};
module.exports.summary = summary;
module.exports.aggregate = aggregate;
module.exports.parseCsv = parseCsv;
module.exports.periodKey = periodKey;
