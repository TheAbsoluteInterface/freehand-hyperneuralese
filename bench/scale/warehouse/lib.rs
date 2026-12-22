use std::cmp::Ordering;
use std::collections::{BTreeMap, HashMap};

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Sku {
    pub code: String,
    pub category: String,
    pub unit_cost_cents: i64,
    pub weight_grams: u32,
    pub hazmat: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Batch {
    pub batch_id: String,
    pub sku_code: String,
    pub received_day: u32,
    pub quantity: u32,
    pub expires_day: Option<u32>,
    pub location: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct OrderLine {
    pub order_id: String,
    pub sku_code: String,
    pub quantity: u32,
    pub priority: u8,
    pub requested_day: u32,
    pub destination: String,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct StockTransfer {
    pub transfer_id: String,
    pub sku_code: String,
    pub from_location: String,
    pub to_location: String,
    pub quantity: u32,
    pub scheduled_day: u32,
    pub temperature_controlled: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Allocation {
    pub order_id: String,
    pub sku_code: String,
    pub batch_id: String,
    pub quantity: u32,
    pub charged_cents: i64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Shortfall {
    pub order_id: String,
    pub sku_code: String,
    pub missing_quantity: u32,
    pub requested_day: u32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct FulfillmentResult {
    pub allocations: Vec<Allocation>,
    pub shortfalls: Vec<Shortfall>,
    pub remaining_by_batch: BTreeMap<String, u32>,
    pub total_revenue_cents: i64,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct TransferPlan {
    pub accepted: Vec<StockTransfer>,
    pub rejected: Vec<(String, String)>,
    pub post_move_balance: BTreeMap<String, BTreeMap<String, u32>>,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct InventoryMetrics {
    pub sku_count: usize,
    pub batch_count: usize,
    pub total_units: u64,
    pub inventory_value_cents: i64,
    pub expiring_units: u64,
    pub hazmat_units: u64,
    pub average_unit_cost_cents: i64,
}

pub fn validate_sku(sku: &Sku) -> Result<(), String> {
    if sku.code.trim().is_empty() || sku.code.len() > 40 {
        return Err(format!("invalid sku code: {}", sku.code));
    }
    if sku.category.trim().is_empty() || sku.category.len() > 64 {
        return Err(format!("invalid category for sku {}", sku.code));
    }
    if sku.unit_cost_cents <= 0 {
        return Err(format!("non-positive cost for sku {}", sku.code));
    }
    if sku.weight_grams == 0 || sku.weight_grams > 500_000 {
        return Err(format!("invalid weight for sku {}", sku.code));
    }
    Ok(())
}

pub fn validate_batch(batch: &Batch, known_skus: &HashMap<String, Sku>) -> Result<(), String> {
    if batch.batch_id.trim().is_empty() || batch.batch_id.len() > 48 {
        return Err(format!("invalid batch id: {}", batch.batch_id));
    }
    if !known_skus.contains_key(&batch.sku_code) {
        return Err(format!(
            "unknown sku {} in batch {}",
            batch.sku_code, batch.batch_id
        ));
    }
    if batch.quantity == 0 {
        return Err(format!("zero quantity batch {}", batch.batch_id));
    }
    if batch.location.trim().is_empty() || batch.location.len() > 40 {
        return Err(format!("invalid location in batch {}", batch.batch_id));
    }
    if let Some(exp) = batch.expires_day {
        if exp <= batch.received_day {
            return Err(format!("batch {} expires before receipt", batch.batch_id));
        }
        if exp > 36_500 {
            return Err(format!("batch {} expiration out of range", batch.batch_id));
        }
    }
    if batch.received_day > 36_500 {
        return Err(format!(
            "batch {} received day out of range",
            batch.batch_id
        ));
    }
    Ok(())
}

pub fn validate_order_line(
    line: &OrderLine,
    known_skus: &HashMap<String, Sku>,
) -> Result<(), String> {
    if line.order_id.trim().is_empty() || line.order_id.len() > 48 {
        return Err(format!("invalid order id: {}", line.order_id));
    }
    if !known_skus.contains_key(&line.sku_code) {
        return Err(format!(
            "unknown sku {} in order {}",
            line.sku_code, line.order_id
        ));
    }
    if line.quantity == 0 || line.quantity > 1_000_000 {
        return Err(format!("invalid quantity in order {}", line.order_id));
    }
    if line.priority > 9 {
        return Err(format!("invalid priority in order {}", line.order_id));
    }
    if line.requested_day > 36_500 {
        return Err(format!("invalid requested day in order {}", line.order_id));
    }
    if line.destination.trim().is_empty() || line.destination.len() > 40 {
        return Err(format!("invalid destination in order {}", line.order_id));
    }
    Ok(())
}

pub fn validate_transfer(
    transfer: &StockTransfer,
    known_skus: &HashMap<String, Sku>,
) -> Result<(), String> {
    if transfer.transfer_id.trim().is_empty() || transfer.transfer_id.len() > 48 {
        return Err(format!("invalid transfer id: {}", transfer.transfer_id));
    }
    if !known_skus.contains_key(&transfer.sku_code) {
        return Err(format!(
            "unknown sku {} in transfer {}",
            transfer.sku_code, transfer.transfer_id
        ));
    }
    if transfer.from_location.trim().is_empty() || transfer.from_location.len() > 40 {
        return Err(format!(
            "invalid source location in transfer {}",
            transfer.transfer_id
        ));
    }
    if transfer.to_location.trim().is_empty() || transfer.to_location.len() > 40 {
        return Err(format!(
            "invalid destination in transfer {}",
            transfer.transfer_id
        ));
    }
    if transfer.from_location == transfer.to_location {
        return Err(format!("self transfer {}", transfer.transfer_id));
    }
    if transfer.quantity == 0 || transfer.quantity > 1_000_000 {
        return Err(format!(
            "invalid quantity in transfer {}",
            transfer.transfer_id
        ));
    }
    if transfer.scheduled_day > 36_500 {
        return Err(format!(
            "invalid scheduled day in transfer {}",
            transfer.transfer_id
        ));
    }
    Ok(())
}

pub fn effective_quantity(
    batch: &Batch,
    reserved_by_batch: &BTreeMap<String, u32>,
    on_day: u32,
) -> u32 {
    if let Some(exp) = batch.expires_day {
        if exp < on_day {
            return 0;
        }
    }
    let reserved = reserved_by_batch.get(&batch.batch_id).copied().unwrap_or(0);
    batch.quantity.saturating_add(reserved)
}

pub fn batch_order_cmp(a: &Batch, b: &Batch) -> Ordering {
    let a_exp = a.expires_day.unwrap_or(u32::MAX);
    let b_exp = b.expires_day.unwrap_or(u32::MAX);
    a_exp
        .cmp(&b_exp)
        .then_with(|| a.received_day.cmp(&b.received_day))
        .then_with(|| a.batch_id.cmp(&b.batch_id))
}

pub fn indexed_batches(batches: &[Batch]) -> BTreeMap<String, Vec<Batch>> {
    let mut by_sku: BTreeMap<String, Vec<Batch>> = BTreeMap::new();
    for batch in batches {
        by_sku
            .entry(batch.sku_code.clone())
            .or_default()
            .push(batch.clone());
    }
    for list in by_sku.values_mut() {
        list.sort_by(batch_order_cmp);
    }
    by_sku
}

pub fn order_sort_key(line: &OrderLine) -> (u32, u8, u32, String, String) {
    (
        line.requested_day,
        line.priority,
        line.quantity,
        line.order_id.clone(),
        line.sku_code.clone(),
    )
}

pub fn sort_orders(lines: &[OrderLine]) -> Vec<OrderLine> {
    let mut sorted = lines.to_vec();
    sorted.sort_by(|a, b| order_sort_key(a).cmp(&order_sort_key(b)));
    sorted
}

pub fn eligible_batches<'a>(
    batch_index: &'a BTreeMap<String, Vec<Batch>>,
    sku_code: &str,
    destination: &str,
    on_day: u32,
) -> Vec<&'a Batch> {
    let Some(list) = batch_index.get(sku_code) else {
        return Vec::new();
    };
    list.iter()
        .filter(|batch| {
            batch.location != destination
                && batch.expires_day.map(|exp| exp > on_day).unwrap_or(true)
                && batch.quantity > 0
        })
        .collect()
}

pub fn allocate_order_line(
    line: &OrderLine,
    sku: &Sku,
    batch_index: &BTreeMap<String, Vec<Batch>>,
    remaining: &mut BTreeMap<String, u32>,
    allocations: &mut Vec<Allocation>,
) -> u32 {
    let candidates = eligible_batches(
        batch_index,
        &line.sku_code,
        &line.destination,
        line.requested_day,
    );
    let mut needed = line.quantity;
    for batch in candidates {
        if needed == 0 {
            break;
        }
        let available = remaining
            .get(&batch.batch_id)
            .copied()
            .unwrap_or(batch.quantity);
        if available == 0 {
            continue;
        }
        let take = available.min(needed);
        let after = available - take;
        remaining.insert(batch.batch_id.clone(), after);
        allocations.push(Allocation {
            order_id: line.order_id.clone(),
            sku_code: line.sku_code.clone(),
            batch_id: batch.batch_id.clone(),
            quantity: take,
            charged_cents: sku.unit_cost_cents.saturating_mul(take as i64),
        });
        needed -= take;
    }
    needed
}

pub fn fulfill_orders(
    skus: &HashMap<String, Sku>,
    batches: &[Batch],
    orders: &[OrderLine],
) -> Result<FulfillmentResult, String> {
    for sku in skus.values() {
        validate_sku(sku)?;
    }
    for batch in batches {
        validate_batch(batch, skus)?;
    }
    for line in orders {
        validate_order_line(line, skus)?;
    }
    let batch_index = indexed_batches(batches);
    let mut remaining: BTreeMap<String, u32> = BTreeMap::new();
    for batch in batches {
        remaining.insert(batch.batch_id.clone(), batch.quantity);
    }
    let sorted = sort_orders(orders);
    let mut allocations = Vec::new();
    let mut shortfalls = Vec::new();
    for line in &sorted {
        let Some(sku) = skus.get(&line.sku_code) else {
            continue;
        };
        let shortage =
            allocate_order_line(line, sku, &batch_index, &mut remaining, &mut allocations);
        if shortage > 0 {
            shortfalls.push(Shortfall {
                order_id: line.order_id.clone(),
                sku_code: line.sku_code.clone(),
                missing_quantity: shortage,
                requested_day: line.requested_day,
            });
        }
    }
    allocations.sort_by(|a, b| {
        a.order_id
            .cmp(&b.order_id)
            .then_with(|| a.sku_code.cmp(&b.sku_code))
            .then_with(|| a.batch_id.cmp(&b.batch_id))
    });
    shortfalls.sort_by(|a, b| {
        a.requested_day
            .cmp(&b.requested_day)
            .then_with(|| a.order_id.cmp(&b.order_id))
            .then_with(|| a.sku_code.cmp(&b.sku_code))
    });
    let total_revenue_cents = allocations
        .iter()
        .fold(0i64, |acc, item| acc.saturating_add(item.charged_cents));
    Ok(FulfillmentResult {
        allocations,
        shortfalls,
        remaining_by_batch: remaining,
        total_revenue_cents,
    })
}

pub fn location_balances(
    remaining: &BTreeMap<String, u32>,
    batches: &[Batch],
) -> BTreeMap<String, BTreeMap<String, u32>> {
    let mut balances: BTreeMap<String, BTreeMap<String, u32>> = BTreeMap::new();
    for batch in batches {
        let qty = remaining
            .get(&batch.batch_id)
            .copied()
            .unwrap_or(batch.quantity);
        if qty > 0 {
            balances
                .entry(batch.location.clone())
                .or_default()
                .entry(batch.sku_code.clone())
                .and_modify(|v| *v = v.saturating_add(qty))
                .or_insert(qty);
        }
    }
    balances
}

pub fn plan_transfers(
    skus: &HashMap<String, Sku>,
    batches: &[Batch],
    remaining: &BTreeMap<String, u32>,
    transfers: &[StockTransfer],
) -> Result<TransferPlan, String> {
    for sku in skus.values() {
        validate_sku(sku)?;
    }
    for batch in batches {
        validate_batch(batch, skus)?;
    }
    for transfer in transfers {
        validate_transfer(transfer, skus)?;
    }
    let mut balances = location_balances(remaining, batches);
    let mut ordered = transfers.to_vec();
    ordered.sort_by(|a, b| {
        a.scheduled_day
            .cmp(&b.scheduled_day)
            .then_with(|| a.transfer_id.cmp(&b.transfer_id))
    });
    let mut accepted = Vec::new();
    let mut rejected = Vec::new();
    for transfer in ordered {
        let available = balances
            .get(&transfer.from_location)
            .and_then(|m| m.get(&transfer.sku_code))
            .copied()
            .unwrap_or(0);
        if available < transfer.quantity {
            rejected.push((
                transfer.transfer_id.clone(),
                format!(
                    "insufficient stock at {} (available {})",
                    transfer.from_location, available
                ),
            ));
            continue;
        }
        if transfer.temperature_controlled {
            let sku = &skus[&transfer.sku_code];
            if sku.hazmat && transfer.to_location.contains("AMBIENT") {
                rejected.push((
                    transfer.transfer_id.clone(),
                    "hazmat requires temperature-controlled end location".to_string(),
                ));
                continue;
            }
        }
        let from_map = balances.entry(transfer.from_location.clone()).or_default();
        let before = from_map.get(&transfer.sku_code).copied().unwrap_or(0);
        let after = before - transfer.quantity;
        if after == 0 {
            from_map.remove(&transfer.sku_code);
        } else {
            from_map.insert(transfer.sku_code.clone(), after);
        }
        balances
            .entry(transfer.to_location.clone())
            .or_default()
            .entry(transfer.sku_code.clone())
            .and_modify(|v| *v = v.saturating_add(transfer.quantity))
            .or_insert(transfer.quantity);
        accepted.push(transfer);
    }
    Ok(TransferPlan {
        accepted,
        rejected,
        post_move_balance: balances,
    })
}

pub fn expiring_in_window(
    batches: &[Batch],
    remaining: &BTreeMap<String, u32>,
    on_day: u32,
    window_days: u32,
) -> Vec<(String, u32)> {
    let horizon = on_day.saturating_add(window_days);
    let mut out = Vec::new();
    for batch in batches {
        let Some(exp) = batch.expires_day else {
            continue;
        };
        if exp < on_day || exp >= horizon {
            continue;
        }
        let qty = remaining
            .get(&batch.batch_id)
            .copied()
            .unwrap_or(batch.quantity);
        if qty > 0 {
            out.push((batch.batch_id.clone(), qty));
        }
    }
    out.sort_by(|a, b| {
        let ea = batches
            .iter()
            .find(|x| x.batch_id == a.0)
            .and_then(|x| x.expires_day)
            .unwrap_or(u32::MAX);
        let eb = batches
            .iter()
            .find(|x| x.batch_id == b.0)
            .and_then(|x| x.expires_day)
            .unwrap_or(u32::MAX);
        ea.cmp(&eb).then_with(|| a.0.cmp(&b.0))
    });
    out
}

pub fn compute_metrics(
    skus: &HashMap<String, Sku>,
    batches: &[Batch],
    remaining: &BTreeMap<String, u32>,
    on_day: u32,
) -> InventoryMetrics {
    let mut total_units: u64 = 0;
    let mut inventory_value_cents: i64 = 0;
    let mut expiring_units: u64 = 0;
    let mut hazmat_units: u64 = 0;
    let mut batch_count = 0usize;
    for batch in batches {
        let qty = remaining
            .get(&batch.batch_id)
            .copied()
            .unwrap_or(batch.quantity);
        if qty == 0 {
            continue;
        }
        batch_count += 1;
        total_units = total_units.saturating_add(qty as u64);
        if let Some(sku) = skus.get(&batch.sku_code) {
            inventory_value_cents = inventory_value_cents
                .saturating_add(sku.unit_cost_cents.saturating_mul(qty as i64));
            if sku.hazmat {
                hazmat_units = hazmat_units.saturating_add(qty as u64);
            }
        }
        if batch.expires_day.map(|e| e <= on_day + 30).unwrap_or(false) {
            expiring_units = expiring_units.saturating_add(qty as u64);
        }
    }
    let average_unit_cost_cents = if total_units == 0 {
        0
    } else {
        inventory_value_cents / total_units as i64
    };
    InventoryMetrics {
        sku_count: skus.len(),
        batch_count,
        total_units,
        inventory_value_cents,
        expiring_units,
        hazmat_units,
        average_unit_cost_cents,
    }
}

pub fn backorder_summary(
    shortfalls: &[Shortfall],
    orders: &[OrderLine],
) -> BTreeMap<String, (u32, u32)> {
    let mut by_sku: BTreeMap<String, (u32, u32)> = BTreeMap::new();
    let priority_lookup: HashMap<&str, u8> = orders
        .iter()
        .map(|o| (o.order_id.as_str(), o.priority))
        .collect();
    for shortfall in shortfalls {
        let prio = priority_lookup
            .get(shortfall.order_id.as_str())
            .copied()
            .unwrap_or(9);
        let entry = by_sku.entry(shortfall.sku_code.clone()).or_insert((0, 0));
        entry.0 = entry.0.saturating_add(shortfall.missing_quantity);
        entry.1 = entry.1.max(prio as u32);
    }
    by_sku
}

pub fn batch_utilization(
    batches: &[Batch],
    remaining: &BTreeMap<String, u32>,
) -> Vec<(String, f64)> {
    let mut out = Vec::new();
    for batch in batches {
        if batch.quantity == 0 {
            continue;
        }
        let rem = remaining
            .get(&batch.batch_id)
            .copied()
            .unwrap_or(batch.quantity);
        let used = batch.quantity.saturating_sub(rem);
        let ratio = used as f64 / batch.quantity as f64;
        out.push((batch.batch_id.clone(), ratio));
    }
    out.sort_by(|a, b| {
        b.1.partial_cmp(&a.1)
            .unwrap_or(Ordering::Equal)
            .then_with(|| a.0.cmp(&b.0))
    });
    out
}

pub fn reconcile_transfers(
    accepted: &[StockTransfer],
    rejected: &[(String, String)],
    balances: &BTreeMap<String, BTreeMap<String, u32>>,
) -> BTreeMap<String, u32> {
    let mut per_location: BTreeMap<String, u32> = BTreeMap::new();
    for (loc, skus) in balances {
        let mut total = 0u32;
        for qty in skus.values() {
            total = total.saturating_add(*qty);
        }
        if total > 0 {
            per_location.insert(loc.clone(), total);
        }
    }
    let accepted_total: u32 = accepted
        .iter()
        .fold(0u32, |acc, t| acc.saturating_add(t.quantity));
    let rejected_total: u32 = rejected.len() as u32;
    per_location
        .entry("__accepted_total".to_string())
        .and_modify(|v| *v = v.saturating_add(accepted_total))
        .or_insert(accepted_total);
    per_location
        .entry("__rejected_count".to_string())
        .and_modify(|v| *v = v.saturating_add(rejected_total))
        .or_insert(rejected_total);
    per_location
}
