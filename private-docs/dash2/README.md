# dash2

Cost and usage reports for integrations and tools. Deployed to the Vercel project `dash2` (team sursea).

- Login: Basic auth. Username in env `DASH_USER`, password in env `DASH_PASSWORD` (Vercel project settings, never in this repo).
- Data: `data/subscriptions.csv` (static costs, plan levels, quotas) and `data/usage.csv` (date, vendor, service, metric, units, cost_usd, source). Edit and redeploy.
- Views: overview, subscriptions, usage by daily, weekly, monthly, quarterly and annual period, statements view (income statement, cash flow, balance sheet), DevOps view (cost per unit, quota utilization), CSV downloads.
- Amounts marked `to_confirm` have no figure until the owner supplies them. Nothing is estimated.
