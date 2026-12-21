pub fn parse_records(input: &str) -> Vec<Vec<String>> {
    let mut records: Vec<Vec<String>> = Vec::new();
    let mut fields: Vec<String> = Vec::new();
    let mut field = String::new();
    let mut chars = input.chars().peekable();
    while let Some(ch) = chars.next() {
        match ch {
            '\\' => {
                if let Some(next) = chars.next() {
                    field.push(next);
                }
            }
            ',' => {
                fields.push(std::mem::take(&mut field));
            }
            ';' => {
                fields.push(std::mem::take(&mut field));
                records.push(std::mem::take(&mut fields));
            }
            other => field.push(other),
        }
    }
    fields.push(field);
    records.push(fields);
    records
}

pub fn count_records(input: &str) -> usize {
    let records = parse_records(input);
    records.iter().filter(|fields| !fields.is_empty()).count()
}

pub fn first_field(input: &str) -> Option<String> {
    parse_records(input)
        .first()
        .and_then(|fields| fields.first())
        .cloned()
}
