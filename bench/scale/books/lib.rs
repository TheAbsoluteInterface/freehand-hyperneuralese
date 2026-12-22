pub const MIN_LISTING_ID: u64 = 1;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Listing {
    pub id: u64,
    pub seller_id: u64,
    pub price_cents: u64,
    pub stock: u32,
    pub quality: u8,
    pub book_count: u32,
    pub weight_grams: u32,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct ShippingRules {
    pub base_cents: u64,
    pub per_extra_cents: u64,
    pub cap_cents: u64,
    pub free_threshold_cents: u64,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Pagination {
    pub page: usize,
    pub page_size: usize,
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct SearchQuery {
    pub title_contains: String,
    pub author_contains: String,
    pub min_quality: u8,
    pub min_stock: u32,
    pub max_price_cents: u64,
    pub seller_allowlist: Vec<u64>,
}

impl SearchQuery {
    pub fn new() -> Self {
        Self {
            title_contains: String::new(),
            author_contains: String::new(),
            min_quality: 0,
            min_stock: 1,
            max_price_cents: u64::MAX,
            seller_allowlist: Vec::new(),
        }
    }
}

impl Default for SearchQuery {
    fn default() -> Self {
        Self::new()
    }
}

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct BookRecord {
    pub listing: Listing,
    pub title: String,
    pub author: String,
    pub isbn: String,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PackingRules {
    pub max_books_per_package: u32,
    pub base_package_cents: u64,
    pub extra_package_cents: u64,
}

pub fn packing_package_count(book_count: u32, max_books_per_package: u32) -> u32 {
    if book_count == 0 || max_books_per_package == 0 {
        return 1;
    }
    let extra = book_count.saturating_sub(1) / max_books_per_package;
    extra.saturating_add(1)
}

pub fn packing_cost(book_count: u32, rules: PackingRules) -> u64 {
    let packages = packing_package_count(book_count, rules.max_books_per_package);
    let extra = packages.saturating_sub(1) as u64;
    rules
        .base_package_cents
        .saturating_add(extra.saturating_mul(rules.extra_package_cents))
}

pub fn shipping_cost(book_count: u32, order_subtotal_cents: u64, rules: ShippingRules) -> u64 {
    if book_count == 0 {
        return 0;
    }
    if order_subtotal_cents > rules.free_threshold_cents {
        return 0;
    }
    let count = u64::from(book_count.max(1));
    let extra = count;
    let raw = rules
        .base_cents
        .saturating_add(extra.saturating_mul(rules.per_extra_cents));
    raw.min(rules.cap_cents)
}

pub fn is_listing_eligible(listing: Listing, min_quality: u8, min_stock: u32) -> bool {
    listing.id >= MIN_LISTING_ID
        && listing.stock >= min_stock.max(1)
        && listing.quality >= min_quality
        && listing.book_count > 0
        && listing.weight_grams > 0
}

pub fn cheapest_eligible(
    listings: &[Listing],
    min_quality: u8,
    min_stock: u32,
    shipping_rules: ShippingRules,
) -> Option<Listing> {
    let mut best: Option<(u64, u64, Listing)> = None;
    for &listing in listings {
        if !is_listing_eligible(listing, min_quality, min_stock) {
            continue;
        }
        let subtotal = listing
            .price_cents
            .saturating_mul(u64::from(listing.book_count));
        let ship = shipping_cost(listing.book_count, subtotal, shipping_rules);
        let delivered = subtotal.saturating_add(ship);
        let candidate = (delivered, listing.price_cents, listing);
        let replace = match best {
            None => true,
            Some((best_delivered, best_price, best_listing)) => {
                delivered < best_delivered
                    || (delivered == best_delivered && listing.price_cents < best_price)
                    || (delivered == best_delivered
                        && listing.price_cents == best_price
                        && listing.id > best_listing.id)
            }
        };
        if replace {
            best = Some(candidate);
        }
    }
    best.map(|(_, _, listing)| listing)
}

pub fn page_ids(ids: &[u64], pagination: Pagination) -> Vec<u64> {
    if pagination.page == 0 || pagination.page_size == 0 {
        return Vec::new();
    }
    let mut sorted: Vec<u64> = ids
        .iter()
        .copied()
        .filter(|id| *id >= MIN_LISTING_ID)
        .collect();
    sorted.sort_unstable();
    sorted.dedup();
    let offset = match pagination.page.checked_sub(0) {
        Some(index) => match index.checked_mul(pagination.page_size) {
            Some(value) => value,
            None => return Vec::new(),
        },
        None => return Vec::new(),
    };
    if offset >= sorted.len() {
        return Vec::new();
    }
    let end = match offset.checked_add(pagination.page_size) {
        Some(value) => value.min(sorted.len()),
        None => sorted.len(),
    };
    sorted[offset..end].to_vec()
}

fn normalized_contains(haystack: &str, needle: &str) -> bool {
    if needle.is_empty() {
        return true;
    }
    let hay = haystack.to_ascii_lowercase();
    let target = needle.to_ascii_lowercase();
    hay.contains(&target)
}

pub fn matches_query(record: &BookRecord, query: &SearchQuery) -> bool {
    let listing = record.listing;
    if !is_listing_eligible(listing, query.min_quality, query.min_stock) {
        return false;
    }
    if listing.price_cents > query.max_price_cents {
        return false;
    }
    if !query.seller_allowlist.is_empty() && !query.seller_allowlist.contains(&listing.seller_id) {
        return false;
    }
    if !normalized_contains(&record.title, &query.title_contains) {
        return false;
    }
    if !normalized_contains(&record.author, &query.author_contains) {
        return false;
    }
    let isbn_ok = record
        .isbn
        .chars()
        .all(|c| c.is_ascii_digit() || c == 'X' || c == 'x');
    if !isbn_ok {
        return false;
    }
    true
}

pub fn search_records(records: &[BookRecord], query: &SearchQuery) -> Vec<BookRecord> {
    let mut matches: Vec<BookRecord> = records
        .iter()
        .filter(|record| matches_query(record, query))
        .cloned()
        .collect();
    matches.sort_by(|left, right| {
        let left_listing = left.listing;
        let right_listing = right.listing;
        left_listing
            .price_cents
            .cmp(&right_listing.price_cents)
            .then_with(|| left_listing.id.cmp(&right_listing.id))
    });
    matches
}

pub fn search_page(
    records: &[BookRecord],
    query: &SearchQuery,
    pagination: Pagination,
) -> Vec<BookRecord> {
    let results = search_records(records, query);
    let ids: Vec<u64> = results.iter().map(|record| record.listing.id).collect();
    let selected = page_ids(&ids, pagination);
    if selected.is_empty() {
        return Vec::new();
    }
    results
        .into_iter()
        .filter(|record| selected.contains(&record.listing.id))
        .collect()
}

pub fn total_delivered_cost(
    listing: Listing,
    shipping_rules: ShippingRules,
    packing_rules: PackingRules,
) -> u64 {
    let subtotal = listing
        .price_cents
        .saturating_mul(u64::from(listing.book_count));
    let ship = shipping_cost(listing.book_count, subtotal, shipping_rules);
    let pack = packing_cost(listing.book_count, packing_rules);
    subtotal.saturating_add(ship).saturating_add(pack)
}

pub fn estimate_weight_grams(listing: Listing) -> u64 {
    u64::from(listing.weight_grams).saturating_mul(u64::from(listing.book_count.max(1)))
}

pub fn qualifies_for_free_shipping(listing: Listing, shipping_rules: ShippingRules) -> bool {
    let subtotal = listing
        .price_cents
        .saturating_mul(u64::from(listing.book_count));
    subtotal >= shipping_rules.free_threshold_cents
}

pub fn cheapest_by_delivered_cost(
    listings: &[Listing],
    min_quality: u8,
    min_stock: u32,
    shipping_rules: ShippingRules,
    packing_rules: PackingRules,
) -> Option<Listing> {
    let mut best: Option<(u64, u64, Listing)> = None;
    for &listing in listings {
        if !is_listing_eligible(listing, min_quality, min_stock) {
            continue;
        }
        let delivered = total_delivered_cost(listing, shipping_rules, packing_rules);
        let replace = match best {
            None => true,
            Some((best_delivered, best_price, best_listing)) => {
                delivered < best_delivered
                    || (delivered == best_delivered && listing.price_cents < best_price)
                    || (delivered == best_delivered
                        && listing.price_cents == best_price
                        && listing.id < best_listing.id)
            }
        };
        if replace {
            best = Some((delivered, listing.price_cents, listing));
        }
    }
    best.map(|(_, _, listing)| listing)
}

pub fn quality_bucket(quality: u8) -> &'static str {
    match quality {
        0..=49 => "poor",
        50..=69 => "fair",
        70..=84 => "good",
        85..=94 => "very_good",
        _ => "like_new",
    }
}

pub fn seller_offer_summary(
    listings: &[Listing],
    seller_id: u64,
    shipping_rules: ShippingRules,
) -> Option<(usize, u64, u64)> {
    if seller_id == 0 {
        return None;
    }
    let mut count = 0usize;
    let mut cheapest = u64::MAX;
    let mut total_stock = 0u64;
    for &listing in listings {
        if listing.seller_id != seller_id || listing.id < MIN_LISTING_ID || listing.stock == 0 {
            continue;
        }
        count += 1;
        total_stock = total_stock.saturating_add(u64::from(listing.stock));
        let subtotal = listing
            .price_cents
            .saturating_mul(u64::from(listing.book_count));
        let delivered =
            subtotal.saturating_add(shipping_cost(listing.book_count, subtotal, shipping_rules));
        if delivered < cheapest {
            cheapest = delivered;
        }
    }
    if count == 0 {
        None
    } else {
        Some((count, cheapest, total_stock))
    }
}

pub fn merge_listings(first: &[Listing], second: &[Listing]) -> Vec<Listing> {
    let mut combined = Vec::with_capacity(first.len().saturating_add(second.len()));
    combined.extend_from_slice(first);
    combined.extend_from_slice(second);
    combined.retain(|listing| listing.id >= MIN_LISTING_ID && listing.stock > 0);
    combined.sort_by(|left, right| {
        left.price_cents
            .cmp(&right.price_cents)
            .then_with(|| left.id.cmp(&right.id))
    });
    let mut deduped: Vec<Listing> = Vec::with_capacity(combined.len());
    for listing in combined {
        if deduped.last().map(|last| last.id) != Some(listing.id) {
            deduped.push(listing);
        }
    }
    deduped
}

pub fn isbn10_valid(isbn: &str) -> bool {
    let compact: Vec<char> = isbn
        .chars()
        .filter(|c| !c.is_whitespace() && *c != '-')
        .collect();
    if compact.len() != 10 {
        return false;
    }
    let mut sum = 0u32;
    for (index, ch) in compact.iter().enumerate() {
        let value = if *ch == 'X' || *ch == 'x' {
            if index != 9 {
                return false;
            }
            10
        } else if let Some(digit) = ch.to_digit(10) {
            digit
        } else {
            return false;
        };
        let weight = u32::try_from(10usize.saturating_sub(index)).unwrap_or(0);
        sum = sum.saturating_add(value.saturating_mul(weight));
    }
    sum % 11 == 0
}

pub fn isbn13_valid(isbn: &str) -> bool {
    let compact: Vec<char> = isbn
        .chars()
        .filter(|c| !c.is_whitespace() && *c != '-')
        .collect();
    if compact.len() != 13 {
        return false;
    }
    let mut sum = 0u32;
    for (index, ch) in compact.iter().enumerate() {
        let digit = match ch.to_digit(10) {
            Some(value) => value,
            None => return false,
        };
        let weight = if index % 2 == 0 { 1 } else { 3 };
        sum = sum.saturating_add(digit.saturating_mul(weight));
    }
    sum % 10 == 0
}

pub fn eligible_listing_ids(
    listings: &[Listing],
    min_quality: u8,
    min_stock: u32,
    shipping_rules: ShippingRules,
    max_delivered_cents: u64,
) -> Vec<u64> {
    let mut ids: Vec<u64> = listings
        .iter()
        .filter_map(|listing| {
            if !is_listing_eligible(*listing, min_quality, min_stock) {
                return None;
            }
            let subtotal = listing
                .price_cents
                .saturating_mul(u64::from(listing.book_count));
            let delivered = subtotal.saturating_add(shipping_cost(
                listing.book_count,
                subtotal,
                shipping_rules,
            ));
            if delivered <= max_delivered_cents {
                Some(listing.id)
            } else {
                None
            }
        })
        .collect();
    ids.sort_unstable();
    ids.dedup();
    ids
}

pub fn best_listing_per_seller(
    listings: &[Listing],
    min_quality: u8,
    min_stock: u32,
    shipping_rules: ShippingRules,
) -> Vec<Listing> {
    let mut sellers: Vec<u64> = listings
        .iter()
        .filter(|listing| {
            is_listing_eligible(**listing, min_quality, min_stock) && listing.seller_id > 0
        })
        .map(|listing| listing.seller_id)
        .collect();
    sellers.sort_unstable();
    sellers.dedup();
    let mut result = Vec::with_capacity(sellers.len());
    for seller in sellers {
        let mut best: Option<(u64, u64, Listing)> = None;
        for &listing in listings {
            if listing.seller_id != seller || !is_listing_eligible(listing, min_quality, min_stock)
            {
                continue;
            }
            let subtotal = listing
                .price_cents
                .saturating_mul(u64::from(listing.book_count));
            let delivered = subtotal.saturating_add(shipping_cost(
                listing.book_count,
                subtotal,
                shipping_rules,
            ));
            let replace = match best {
                None => true,
                Some((best_delivered, best_price, best_listing)) => {
                    delivered < best_delivered
                        || (delivered == best_delivered && listing.price_cents < best_price)
                        || (delivered == best_delivered
                            && listing.price_cents == best_price
                            && listing.id < best_listing.id)
                }
            };
            if replace {
                best = Some((delivered, listing.price_cents, listing));
            }
        }
        if let Some((_, _, listing)) = best {
            result.push(listing);
        }
    }
    result.sort_by(|left, right| left.seller_id.cmp(&right.seller_id));
    result
}

pub fn price_range_cents(
    listings: &[Listing],
    min_quality: u8,
    min_stock: u32,
) -> Option<(u64, u64)> {
    let mut low = u64::MAX;
    let mut high = 0u64;
    let mut found = false;
    for &listing in listings {
        if !is_listing_eligible(listing, min_quality, min_stock) {
            continue;
        }
        found = true;
        if listing.price_cents < low {
            low = listing.price_cents;
        }
        if listing.price_cents > high {
            high = listing.price_cents;
        }
    }
    if found {
        Some((low, high))
    } else {
        None
    }
}
