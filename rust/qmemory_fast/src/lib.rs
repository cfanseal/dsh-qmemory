//! Optional PyO3 hot path for qMemory's lexer and text scoring.
//!
//! The public Python signature is:
//!     qmemory_fast.text_scores(nodes: list[dict], query: str) -> dict[str, float]
//! and it must produce the same scores as `qmemory.core.recall.text_scores`.
//!
//! This is deliberately a small, replaceable hot path.  The pure-Python
//! implementation remains the default and the source of truth.

use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};
use std::collections::{HashMap, HashSet};
use std::sync::{Arc, Mutex, OnceLock};

const FIELDS: [&str; 4] = ["trigger", "title", "claim", "body"];
const WEIGHTS: [f64; 4] = [1.8, 1.5, 1.0, 0.6];
const MAX_TOKEN_CACHE: usize = 20_000;

/// Field text -> interned token IDs.  Caching IDs (instead of strings) means
/// warm scoring does no per-token String allocation.
static TOKEN_CACHE: OnceLock<Mutex<HashMap<String, Arc<Vec<u32>>>>> = OnceLock::new();

#[derive(Default)]
struct Interner {
    ids: HashMap<String, u32>,
    next: u32,
}

static INTERNER: OnceLock<Mutex<Interner>> = OnceLock::new();

fn lock_or_recover<T>(mutex: &Mutex<T>) -> std::sync::MutexGuard<'_, T> {
    match mutex.lock() {
        Ok(guard) => guard,
        Err(poisoned) => poisoned.into_inner(),
    }
}

fn is_cjk(c: char) -> bool {
    ('\u{4e00}'..='\u{9fff}').contains(&c)
}

/// Python `qmemory.core.util.tokenize` parity:
/// lower-case; ASCII `[a-z0-9_]+` runs with len >= 2; CJK runs as 2-grams
/// (single CJK code point retained).  Word tokens are emitted before CJK tokens.
fn tokenize_uncached(text: &str) -> Vec<String> {
    if text.is_empty() {
        return Vec::new();
    }
    let lower = text.to_lowercase();
    let mut out = Vec::new();

    // ASCII word runs (the Python regex runs over the whole lower-cased string).
    let mut word = String::new();
    for ch in lower.chars() {
        if ch.is_ascii_alphanumeric() || ch == '_' {
            word.push(ch);
        } else if word.len() >= 2 {
            out.push(std::mem::take(&mut word));
        } else {
            word.clear();
        }
    }
    if word.len() >= 2 {
        out.push(word);
    }

    // CJK runs -> bigrams (or a single character).
    let chars: Vec<char> = lower.chars().collect();
    let mut i = 0;
    while i < chars.len() {
        if is_cjk(chars[i]) {
            let start = i;
            while i < chars.len() && is_cjk(chars[i]) {
                i += 1;
            }
            if i - start == 1 {
                out.push(chars[start].to_string());
            } else {
                for j in start..i - 1 {
                    let mut bigram = String::with_capacity(6);
                    bigram.push(chars[j]);
                    bigram.push(chars[j + 1]);
                    out.push(bigram);
                }
            }
        } else {
            i += 1;
        }
    }
    out
}

fn intern_ids(tokens: Vec<String>) -> Vec<u32> {
    let interner = INTERNER.get_or_init(|| Mutex::new(Interner::default()));
    let mut guard = lock_or_recover(interner);
    let mut out = Vec::with_capacity(tokens.len());
    for token in tokens {
        if let Some(&id) = guard.ids.get(&token) {
            out.push(id);
        } else {
            let id = guard.next;
            guard.next += 1;
            guard.ids.insert(token, id);
            out.push(id);
        }
    }
    out
}

fn tokenize_ids_cached(text: &str) -> Arc<Vec<u32>> {
    let cache = TOKEN_CACHE.get_or_init(|| Mutex::new(HashMap::new()));
    {
        let guard = lock_or_recover(cache);
        if let Some(tokens) = guard.get(text) {
            return Arc::clone(tokens);
        }
    }
    let tokens = Arc::new(intern_ids(tokenize_uncached(text)));
    let mut guard = lock_or_recover(cache);
    if guard.len() >= MAX_TOKEN_CACHE {
        guard.clear();
    }
    guard.insert(text.to_string(), Arc::clone(&tokens));
    tokens
}

fn get_text(d: &Bound<'_, PyDict>, name: &str) -> PyResult<String> {
    match d.get_item(name)? {
        Some(value) => Ok(value.extract::<Option<String>>()?.unwrap_or_default()),
        None => Ok(String::new()),
    }
}

struct PreparedDoc {
    key: String,
    hit_terms: Vec<(u32, [u32; 4])>,
}

#[pyfunction]
fn tokenize(text: &str) -> Vec<String> {
    tokenize_uncached(text)
}

#[pyfunction]
fn text_scores(nodes: &Bound<'_, PyList>, query: &str) -> PyResult<HashMap<String, f64>> {
    let query_ids = intern_ids(tokenize_uncached(query));
    let terms: HashSet<u32> = query_ids.into_iter().collect();
    if terms.is_empty() || nodes.is_empty() {
        return Ok(HashMap::new());
    }

    let n_docs = nodes.len() as f64;
    let mut df: HashMap<u32, usize> = HashMap::new();
    let mut prepared: Vec<PreparedDoc> = Vec::with_capacity(nodes.len());

    for item in nodes.iter() {
        let d = item
            .cast::<PyDict>()
            .map_err(|_| PyValueError::new_err("node must be a dict"))?;
        let key = get_text(d, "key")?;

        // One per-doc map: token id -> frequencies in [trigger, title, claim, body].
        let mut counts: HashMap<u32, [u32; 4]> = HashMap::new();
        for (idx, field) in FIELDS.iter().enumerate() {
            let text = get_text(d, field)?;
            let tokens = tokenize_ids_cached(&text);
            for &id in tokens.iter() {
                let slot = counts.entry(id).or_insert([0; 4]);
                slot[idx] += 1;
            }
        }

        // Only query terms matter; do not materialize an all-token set per doc.
        let mut hit_terms: Vec<(u32, [u32; 4])> = Vec::new();
        for &term in &terms {
            if let Some(tfs) = counts.get(&term) {
                hit_terms.push((term, *tfs));
                *df.entry(term).or_insert(0) += 1;
            }
        }
        prepared.push(PreparedDoc { key, hit_terms });
    }

    let mut out: HashMap<String, f64> = HashMap::new();
    for doc in prepared {
        if doc.hit_terms.is_empty() {
            continue;
        }
        let mut score = 0.0_f64;
        for (term, tfs) in &doc.hit_terms {
            let df_t = *df.get(term).unwrap_or(&0) as f64;
            // Python: math.log(1.0 + (n_docs - df + 0.5) / (df + 0.5))
            let idf = (1.0 + (n_docs - df_t + 0.5) / (df_t + 0.5)).ln();
            let mut best = 0.0_f64;
            for (idx, weight) in WEIGHTS.iter().enumerate() {
                let tf = tfs[idx];
                if tf > 0 {
                    let candidate = weight * (1.0 + (tf as f64).ln());
                    if candidate > best {
                        best = candidate;
                    }
                }
            }
            score += idf * best;
        }
        score *= 0.5 + 0.5 * (doc.hit_terms.len() as f64 / terms.len() as f64);
        if score > 0.0 {
            out.insert(doc.key, (score * 1_000_000.0).round() / 1_000_000.0);
        }
    }
    Ok(out)
}

#[pymodule]
fn qmemory_fast(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add("__version__", "0.1.0")?;
    m.add_function(wrap_pyfunction!(tokenize, m)?)?;
    m.add_function(wrap_pyfunction!(text_scores, m)?)?;
    Ok(())
}
