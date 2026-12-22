pub const MAX_CENTS: i64 = 9_000_000_000_000;
pub const MAX_DAYS: i64 = 3660;

#[derive(Clone, Copy, Debug, PartialEq, Eq, PartialOrd, Ord)]
pub struct Period {
    pub start_day: i64,
    pub end_day: i64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Plan {
    pub id: u64,
    pub base_cents: i64,
    pub included_units: i64,
    pub tiers: Vec<Tier>,
    pub monthly_discount_bps: i64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Tier {
    pub limit_units: i64,
    pub unit_cents: i64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Account {
    pub id: u64,
    pub plan_id: u64,
    pub started_day: i64,
    pub tax_bps: i64,
    pub exempt: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct LineItem {
    pub account_id: u64,
    pub period: Period,
    pub units: i64,
    pub coupon_bps: i64,
    pub cancelled_day: Option<i64>,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct InvoiceLine {
    pub account_id: u64,
    pub gross_cents: i64,
    pub discount_cents: i64,
    pub tax_cents: i64,
    pub total_cents: i64,
    pub billable_days: i64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Invoice {
    pub lines: Vec<InvoiceLine>,
    pub subtotal_cents: i64,
    pub discount_total_cents: i64,
    pub tax_total_cents: i64,
    pub grand_total_cents: i64,
}

fn checked_add(a: i64, b: i64) -> i64 {
    match a.checked_add(b) {
        Some(v) if v <= MAX_CENTS && v >= -MAX_CENTS => v,
        _ => {
            if a > 0 || b > 0 {
                MAX_CENTS
            } else {
                -MAX_CENTS
            }
        }
    }
}

fn checked_mul(a: i64, b: i64) -> i64 {
    match a.checked_mul(b) {
        Some(v) if v <= MAX_CENTS && v >= -MAX_CENTS => v,
        _ => {
            if (a > 0) == (b > 0) {
                MAX_CENTS
            } else {
                -MAX_CENTS
            }
        }
    }
}

fn mul_div_round(a: i64, num: i64, den: i64) -> i64 {
    if den <= 0 {
        return 0;
    }
    let n = a.checked_mul(num).unwrap_or(if (a > 0) == (num > 0) {
        MAX_CENTS
    } else {
        -MAX_CENTS
    });
    let half = den / 2;
    if n >= 0 {
        (n + half) / den
    } else {
        (n - half) / den
    }
}

fn period_days(p: Period) -> i64 {
    p.end_day.saturating_sub(p.start_day).max(0)
}

fn is_valid_period(p: Period) -> bool {
    p.end_day >= p.start_day && p.end_day - p.start_day <= MAX_DAYS
}

fn is_valid_bps(bps: i64) -> bool {
    (0..=10_000).contains(&bps)
}

pub fn validate_plan(plan: &Plan) -> bool {
    if plan.id == 0 || plan.base_cents < 0 || plan.base_cents > MAX_CENTS || plan.included_units < 0
    {
        return false;
    }
    if !is_valid_bps(plan.monthly_discount_bps) {
        return false;
    }
    let mut prev = plan.included_units;
    for tier in &plan.tiers {
        if tier.limit_units <= prev || tier.unit_cents < 0 || tier.unit_cents > MAX_CENTS {
            return false;
        }
        prev = tier.limit_units;
    }
    true
}

pub fn validate_account(account: &Account, plans: &[Plan]) -> bool {
    account.id != 0
        && account.started_day >= 0
        && is_valid_bps(account.tax_bps)
        && plans
            .iter()
            .any(|p| p.id == account.plan_id && validate_plan(p))
}

pub fn validate_line_item(item: &LineItem) -> bool {
    item.account_id != 0
        && is_valid_period(item.period)
        && item.units >= 0
        && item.units <= 9_000_000_000
        && is_valid_bps(item.coupon_bps)
        && match item.cancelled_day {
            Some(d) => d >= item.period.start_day && d <= item.period.end_day,
            None => true,
        }
}

pub fn tiered_price(plan: &Plan, units: i64) -> i64 {
    if units <= 0 || units <= plan.included_units {
        return 0;
    }
    let mut total = 0i64;
    let mut prev = plan.included_units;
    let mut remaining = units;
    for tier in &plan.tiers {
        if remaining <= 0 {
            break;
        }
        let span = tier.limit_units.saturating_sub(prev);
        let take = if span > 0 { remaining.min(span) } else { 0 };
        if take > 0 {
            total = checked_add(total, checked_mul(take, tier.unit_cents));
            remaining -= take;
        }
        prev = tier.limit_units;
    }
    if remaining > 0 {
        let last_rate = plan.tiers.last().map(|t| t.unit_cents).unwrap_or(0);
        total = checked_add(total, checked_mul(remaining, last_rate));
    }
    total
}

pub fn billable_days(period: Period, cancelled: Option<i64>) -> i64 {
    let total = period_days(period);
    if total == 0 {
        return 0;
    }
    match cancelled {
        None => total,
        Some(c) => {
            if c <= period.start_day {
                0
            } else if c >= period.end_day {
                total
            } else {
                c - period.start_day + 1
            }
        }
    }
}

pub fn prorate_cents(amount_cents: i64, billable: i64, period_total: i64) -> i64 {
    if amount_cents <= 0 || billable <= 0 || period_total <= 0 {
        return 0;
    }
    if billable >= period_total {
        return amount_cents;
    }
    mul_div_round(amount_cents, billable, period_total)
}

pub fn apply_discount_bps(amount_cents: i64, bps: i64) -> (i64, i64) {
    if amount_cents <= 0 || bps <= 0 {
        return (0, amount_cents.max(0));
    }
    let clamped = bps.min(10_000);
    let mut discount = mul_div_round(amount_cents, clamped, 10_000);
    if discount > amount_cents {
        discount = amount_cents;
    }
    (discount, amount_cents - discount)
}

pub fn line_gross_charge(plan: &Plan, account: &Account, item: &LineItem) -> Option<i64> {
    if !validate_plan(plan) || !validate_line_item(item) || plan.id != account.plan_id {
        return None;
    }
    let full = tiered_price(plan, item.units);
    let base = checked_add(plan.base_cents, full);
    let total_days = period_days(item.period);
    if total_days == 0 {
        return Some(0);
    }
    let days = billable_days(item.period, item.cancelled_day);
    if days <= 0 {
        return Some(0);
    }
    Some(prorate_cents(base, days, total_days))
}

pub fn compute_invoice_line(
    plan: &Plan,
    account: &Account,
    item: &LineItem,
) -> Option<InvoiceLine> {
    if !validate_account(account, std::slice::from_ref(plan)) {
        return None;
    }
    let gross = line_gross_charge(plan, account, item)?;
    let combined_bps = if item.coupon_bps + plan.monthly_discount_bps > 10_000 {
        10_000
    } else {
        item.coupon_bps + plan.monthly_discount_bps
    };
    let (discount_cents, taxable) = apply_discount_bps(gross, combined_bps);
    let tax_cents = if account.exempt {
        0
    } else {
        mul_div_round(taxable, account.tax_bps, 10_000)
    };
    let total_cents = checked_add(taxable, tax_cents);
    let days = billable_days(item.period, item.cancelled_day);
    Some(InvoiceLine {
        account_id: account.id,
        gross_cents: gross,
        discount_cents,
        tax_cents,
        total_cents,
        billable_days: days,
    })
}

pub fn build_invoice(plans: &[Plan], accounts: &[Account], items: &[LineItem]) -> Option<Invoice> {
    let mut lines = Vec::with_capacity(items.len());
    for item in items {
        let account = accounts.iter().find(|a| a.id == item.account_id)?;
        let plan = plans.iter().find(|p| p.id == account.plan_id)?;
        let line = compute_invoice_line(plan, account, item)?;
        lines.push(line);
    }
    lines.sort_by(|a, b| {
        a.account_id
            .cmp(&b.account_id)
            .then_with(|| a.billable_days.cmp(&b.billable_days))
            .then_with(|| a.total_cents.cmp(&b.total_cents))
    });
    let mut subtotal = 0i64;
    let mut discount = 0i64;
    let mut tax = 0i64;
    let mut grand = 0i64;
    for line in &lines {
        subtotal = checked_add(subtotal, line.gross_cents);
        discount = checked_add(discount, line.discount_cents);
        tax = checked_add(tax, line.tax_cents);
        grand = checked_add(grand, line.total_cents);
    }
    Some(Invoice {
        lines,
        subtotal_cents: subtotal,
        discount_total_cents: discount,
        tax_total_cents: tax,
        grand_total_cents: grand,
    })
}

pub fn total_by_account(invoice: &Invoice) -> Vec<(u64, i64)> {
    let mut sorted: Vec<&InvoiceLine> = invoice.lines.iter().collect();
    sorted.sort_by(|a, b| a.account_id.cmp(&b.account_id));
    let mut out: Vec<(u64, i64)> = Vec::new();
    for line in sorted {
        match out.last_mut() {
            Some((id, sum)) if *id == line.account_id => {
                *sum = checked_add(*sum, line.total_cents);
            }
            _ => out.push((line.account_id, line.total_cents)),
        }
    }
    out
}

pub fn active_accounts_in_period(accounts: &[Account], period: Period) -> Vec<u64> {
    if !is_valid_period(period) {
        return Vec::new();
    }
    let mut ids: Vec<u64> = accounts
        .iter()
        .filter(|a| a.started_day < period.end_day && period.start_day >= 0)
        .map(|a| a.id)
        .collect();
    ids.sort_unstable();
    ids.dedup();
    ids
}

pub fn effective_units(items: &[LineItem], account_id: u64, period: Period) -> i64 {
    if account_id == 0 || !is_valid_period(period) {
        return 0;
    }
    let mut total = 0i64;
    for item in items {
        if item.account_id != account_id {
            continue;
        }
        let overlap_start = item.period.start_day.max(period.start_day);
        let overlap_end = item.period.end_day.max(period.end_day);
        if overlap_end <= overlap_start {
            continue;
        }
        let total_days = period_days(item.period);
        if total_days <= 0 {
            continue;
        }
        let overlap_days = overlap_end - overlap_start;
        let scaled = mul_div_round(item.units, overlap_days, total_days);
        total = checked_add(total, scaled);
    }
    total
}

pub fn reconcile_totals(invoice: &Invoice, tolerance_cents: i64) -> bool {
    let tol = tolerance_cents.max(0);
    let mut gross = 0i64;
    let mut disc = 0i64;
    let mut tax = 0i64;
    let mut tot = 0i64;
    for line in &invoice.lines {
        if line.gross_cents < 0
            || line.discount_cents < 0
            || line.tax_cents < 0
            || line.total_cents < 0
        {
            return false;
        }
        if line.discount_cents > line.gross_cents {
            return false;
        }
        gross = checked_add(gross, line.gross_cents);
        disc = checked_add(disc, line.discount_cents);
        tax = checked_add(tax, line.tax_cents);
        tot = checked_add(tot, line.total_cents);
    }
    let d1 = (gross - invoice.subtotal_cents).abs();
    let d2 = (disc - invoice.discount_total_cents).abs();
    let d3 = (tax - invoice.tax_total_cents).abs();
    let d4 = (tot - invoice.grand_total_cents).abs();
    d1 <= tol && d2 <= tol && d3 <= tol && d4 <= tol
}

pub fn top_accounts(invoice: &Invoice, limit: usize) -> Vec<(u64, i64)> {
    if limit == 0 {
        return Vec::new();
    }
    let mut totals = total_by_account(invoice);
    totals.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    totals.truncate(limit);
    totals
}
