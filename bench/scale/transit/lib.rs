//! Rail timetable, disruption, connection planning and fare calculation reference library.
//! Pure functions only, no external dependencies, Rust 2021.

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Stop {
    pub station: u32,
    pub arrive_min: u32,
    pub depart_min: u32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Service {
    pub id: u32,
    pub operator: u32,
    pub stops: Vec<Stop>,
    pub base_fare_cents: u32,
    pub reservable: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Disruption {
    pub service_id: u32,
    pub from_station: u32,
    pub delay_min: u32,
    pub cancelled: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Leg {
    pub service_id: u32,
    pub operator: u32,
    pub from_station: u32,
    pub to_station: u32,
    pub depart_min: u32,
    pub arrive_min: u32,
    pub fare_cents: u32,
    pub reservable: bool,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Journey {
    pub legs: Vec<Leg>,
    pub depart_min: u32,
    pub arrive_min: u32,
    pub total_fare_cents: u32,
    pub changes: u32,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Passenger {
    pub age: u8,
    pub railcard: bool,
    pub requires_reservation: bool,
}

pub fn validate_stop(stop: &Stop) -> Result<(), &'static str> {
    if stop.station == 0 {
        return Err("station id must be non-zero");
    }
    if stop.depart_min < stop.arrive_min {
        return Err("departure before arrival");
    }
    if stop.depart_min > 24 * 60 * 7 {
        return Err("departure outside operational week");
    }
    Ok(())
}

pub fn validate_service(service: &Service) -> Result<(), &'static str> {
    if service.stops.len() < 2 {
        return Err("service must have at least two stops");
    }
    if service.base_fare_cents == 0 {
        return Err("fare must be positive");
    }
    let mut prev_station = 0u32;
    let mut prev_depart = 0u32;
    for (idx, stop) in service.stops.iter().enumerate() {
        validate_stop(stop)?;
        if idx > 0 {
            if stop.station == prev_station {
                return Err("duplicate consecutive station");
            }
            if stop.arrive_min < prev_depart {
                return Err("stop arrives before previous departure");
            }
        }
        prev_station = stop.station;
        prev_depart = stop.depart_min;
    }
    Ok(())
}

pub fn service_duration(service: &Service) -> Result<u32, &'static str> {
    validate_service(service)?;
    let first = &service.stops[0];
    let last = &service.stops[service.stops.len() - 1];
    if last.arrive_min < first.depart_min {
        return Err("non-positive duration");
    }
    Ok(last.arrive_min - first.depart_min)
}

pub fn apply_disruption(
    service: &Service,
    disruption: &Disruption,
) -> Result<Service, &'static str> {
    validate_service(service)?;
    if service.id != disruption.service_id {
        return Err("disruption service mismatch");
    }
    if disruption.delay_min > 24 * 60 {
        return Err("delay too large");
    }
    let mut stops = service.stops.clone();
    let mut found = false;
    for stop in stops.iter_mut() {
        if stop.station == disruption.from_station {
            found = true;
        }
        if found {
            if disruption.cancelled {
                stop.depart_min = stop.arrive_min;
            } else {
                stop.arrive_min = stop.arrive_min.saturating_add(disruption.delay_min);
                stop.depart_min = stop.depart_min.saturating_add(disruption.delay_min);
            }
        }
    }
    if !found {
        return Err("disruption station not served");
    }
    let mut result = service.clone();
    result.stops = stops;
    if disruption.cancelled {
        let last_idx = result.stops.len() - 1;
        let from_idx = result
            .stops
            .iter()
            .position(|s| s.station == disruption.from_station)
            .unwrap();
        if from_idx >= last_idx {
            return Err("cannot cancel at final stop");
        }
        result.stops.truncate(from_idx + 1);
    }
    validate_service(&result)?;
    Ok(result)
}

pub fn apply_all_disruptions(
    services: &[Service],
    disruptions: &[Disruption],
) -> Result<Vec<Service>, &'static str> {
    let mut out: Vec<Service> = services.to_vec();
    for d in disruptions {
        let mut replaced = false;
        for svc in out.iter_mut() {
            if svc.id == d.service_id {
                *svc = apply_disruption(svc, d)?;
                replaced = true;
                break;
            }
        }
        if !replaced {
            return Err("disruption references unknown service");
        }
    }
    Ok(out)
}

pub fn find_legs(services: &[Service], from: u32, to: u32) -> Vec<Leg> {
    let mut legs = Vec::new();
    if from == 0 || to == 0 || from == to {
        return legs;
    }
    for svc in services {
        if validate_service(svc).is_err() {
            continue;
        }
        let start = svc.stops.iter().position(|s| s.station == from);
        let end = svc.stops.iter().position(|s| s.station == to);
        if let (Some(a), Some(b)) = (start, end) {
            if a < b {
                let from_stop = &svc.stops[a];
                let to_stop = &svc.stops[b];
                let span = (b - a) as u32;
                let total_stops = (svc.stops.len() - 1) as u32;
                let fare = ((svc.base_fare_cents as u64 * span as u64) / total_stops as u64) as u32;
                legs.push(Leg {
                    service_id: svc.id,
                    operator: svc.operator,
                    from_station: from,
                    to_station: to,
                    depart_min: from_stop.depart_min,
                    arrive_min: to_stop.arrive_min,
                    fare_cents: fare.max(50),
                    reservable: svc.reservable,
                });
            }
        }
    }
    legs
}

pub fn min_transfer_minutes(operator_a: u32, operator_b: u32, same_station: bool) -> u32 {
    let base = if operator_a == operator_b { 3 } else { 5 };
    if same_station {
        base
    } else {
        base + 4
    }
}

pub fn plan_direct(services: &[Service], from: u32, to: u32, depart_after: u32) -> Option<Journey> {
    let mut legs = find_legs(services, from, to);
    legs.retain(|l| l.depart_min > depart_after);
    legs.sort_by_key(|l| (l.fare_cents, l.arrive_min));
    let first = legs.into_iter().next()?;
    let journey = Journey {
        depart_min: first.depart_min,
        arrive_min: first.arrive_min,
        total_fare_cents: first.fare_cents,
        changes: 0,
        legs: vec![first],
    };
    Some(journey)
}

pub fn plan_single_change(
    services: &[Service],
    from: u32,
    to: u32,
    via: u32,
    depart_after: u32,
) -> Option<Journey> {
    if from == via || via == to || from == to {
        return None;
    }
    let first_legs = find_legs(services, from, via);
    let second_legs = find_legs(services, via, to);
    let mut best: Option<Journey> = None;
    for a in &first_legs {
        if a.depart_min < depart_after {
            continue;
        }
        for b in &second_legs {
            let gap = min_transfer_minutes(a.operator, b.operator, true);
            if b.depart_min < a.arrive_min.saturating_add(gap) {
                continue;
            }
            if a.service_id == b.service_id {
                continue;
            }
            let total = a.fare_cents.saturating_add(b.fare_cents);
            let candidate = Journey {
                depart_min: a.depart_min,
                arrive_min: b.arrive_min,
                total_fare_cents: total,
                changes: 1,
                legs: vec![a.clone(), b.clone()],
            };
            let better = match &best {
                None => true,
                Some(cur) => {
                    if candidate.arrive_min != cur.arrive_min {
                        candidate.arrive_min < cur.arrive_min
                    } else if candidate.total_fare_cents != cur.total_fare_cents {
                        candidate.total_fare_cents < cur.total_fare_cents
                    } else {
                        candidate.depart_min > cur.depart_min
                    }
                }
            };
            if better {
                best = Some(candidate);
            }
        }
    }
    best
}

pub fn plan_journeys(
    services: &[Service],
    from: u32,
    to: u32,
    via_candidates: &[u32],
    depart_after: u32,
    limit: usize,
) -> Vec<Journey> {
    if limit == 0 {
        return Vec::new();
    }
    let mut out = Vec::new();
    if let Some(j) = plan_direct(services, from, to, depart_after) {
        out.push(j);
    }
    for via in via_candidates {
        if let Some(j) = plan_single_change(services, from, to, *via, depart_after) {
            out.push(j);
        }
    }
    out.sort_by(|a, b| {
        a.changes
            .cmp(&b.changes)
            .then_with(|| a.arrive_min.cmp(&b.arrive_min))
            .then_with(|| a.total_fare_cents.cmp(&b.total_fare_cents))
    });
    out.dedup_by(|a, b| {
        a.depart_min == b.depart_min && a.arrive_min == b.arrive_min && a.changes == b.changes
    });
    out.truncate(limit);
    out
}

pub fn passenger_discount_percent(p: &Passenger) -> u32 {
    if p.age < 5 {
        return 100;
    }
    if p.age < 16 {
        return if p.railcard { 60 } else { 50 };
    }
    if p.age > 60 {
        return if p.railcard { 34 } else { 30 };
    }
    if p.railcard {
        33
    } else {
        0
    }
}

pub fn buyable_fare(journey: &Journey, p: &Passenger) -> Result<u32, &'static str> {
    if journey.legs.is_empty() {
        return Err("journey has no legs");
    }
    for leg in &journey.legs {
        if p.requires_reservation && !leg.reservable {
            return Err("reservation required but leg not reservable");
        }
    }
    let pct = passenger_discount_percent(p);
    if pct > 100 {
        return Err("invalid discount");
    }
    let base = journey.total_fare_cents;
    let discounted = (base as u64 * (100 - pct) as u64) / 100;
    let min_fare = if p.age < 5 { 0 } else { 50 };
    Ok((discounted as u32).max(min_fare))
}

pub fn group_total(journey: &Journey, group: &[Passenger]) -> Result<u32, &'static str> {
    if group.is_empty() {
        return Err("empty group");
    }
    if group.len() > 20 {
        return Err("group too large");
    }
    let mut total: u64 = 0;
    for p in group {
        let f = buyable_fare(journey, p)?;
        total = total.saturating_add(f as u64);
    }
    Ok(total.min(u32::MAX as u64) as u32)
}

pub fn operator_summary(services: &[Service]) -> Vec<(u32, u32, u32)> {
    let mut rows: Vec<(u32, u32, u32)> = Vec::new();
    for svc in services {
        if validate_service(svc).is_err() {
            continue;
        }
        let duration = service_duration(svc).unwrap_or(0);
        if let Some(row) = rows.iter_mut().find(|r| r.0 == svc.operator) {
            row.1 = row.1.saturating_add(1);
            row.2 = row.2.saturating_add(duration);
        } else {
            rows.push((svc.operator, 1, duration));
        }
    }
    rows.sort_by(|a, b| b.1.cmp(&a.1).then_with(|| a.0.cmp(&b.0)));
    rows
}

pub fn disrupted_service_ids(original: &[Service], disrupted: &[Service]) -> Vec<u32> {
    let mut ids = Vec::new();
    for orig in original {
        let matched = disrupted.iter().find(|s| s.id == orig.id);
        let changed = match matched {
            None => true,
            Some(d) => d.stops != orig.stops || d.base_fare_cents != orig.base_fare_cents,
        };
        if changed {
            ids.push(orig.id);
        }
    }
    ids.sort_unstable();
    ids.dedup();
    ids
}

pub fn earliest_viable_departure(journeys: &[Journey], changes_allowed: u32) -> Option<u32> {
    journeys
        .iter()
        .filter(|j| j.changes <= changes_allowed)
        .map(|j| j.depart_min)
        .min()
}

pub fn cheapest_viable_fare(journeys: &[Journey], passengers: &[Passenger]) -> Option<u32> {
    let mut best: Option<u32> = None;
    for j in journeys {
        if let Ok(total) = group_total(j, passengers) {
            best = Some(match best {
                Some(b) => b.min(total),
                None => total,
            });
        }
    }
    best
}

pub fn filter_journeys_by_window(journeys: &[Journey], earliest: u32, latest: u32) -> Vec<Journey> {
    if latest < earliest {
        return Vec::new();
    }
    journeys
        .iter()
        .filter(|j| j.depart_min >= earliest && j.depart_min <= latest)
        .cloned()
        .collect()
}
