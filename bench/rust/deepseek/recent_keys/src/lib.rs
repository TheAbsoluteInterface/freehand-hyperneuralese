pub struct RecentKeys {
    cap: usize,
    order: Vec<String>,
}

impl RecentKeys {
    pub fn new(cap: usize) -> Self {
        Self {
            cap,
            order: Vec::new(),
        }
    }

    pub fn touch(&mut self, key: &str) {
        if self.cap == 0 {
            return;
        }
        let existing = self.order.iter().position(|k| k == key);
        if let Some(i) = existing {
            self.order.swap_remove(i);
        }
        if self.order.len() >= self.cap {
            self.order.pop();
        }
        self.order.insert(0, key.to_string());
    }

    pub fn keys(&self) -> Vec<String> {
        self.order.clone()
    }
}
