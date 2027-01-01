# qmemory_fast

Experimental, **optional** Rust hot path for qMemory text scoring.

The crate exposes:

```python
import qmemory_fast

qmemory_fast.tokenize("毛利率 回升")
qmemory_fast.text_scores(nodes, query)
```

It is a **PyO3 extension**, not a separate process. The extension uses the
CPython stable ABI (`abi3-py311`), so one wheel works on Python 3.11+.
The pure-Python `qmemory.core.recall.text_scores` remains the default and the
fallback; qMemory's default install still has 0 third-party runtime
dependencies.

## Build

Install `maturin` and build a wheel:

```bash
python -m pip install maturin
cd rust/qmemory_fast
maturin build --release
python -m pip install --force-reinstall target/wheels/qmemory_fast-0.1.0-cp311-abi3-win_amd64.whl
```

On the development machine used for this spike, MSVC Build Tools were not
installed. The Rust GNU toolchain and its bundled `rust-lld` were used instead.
That setup needs two extra flags: disable PyO3's raw-dylib path and tell the
linker where `python3.lib` lives.

```powershell
$py = python -c "import sys; print(sys.base_prefix)"
$env:CARGO_TARGET_X86_64_PC_WINDOWS_GNU_LINKER = "$env:USERPROFILE\.rustup\toolchains\stable-x86_64-pc-windows-gnu\lib\rustlib\x86_64-pc-windows-gnu\bin\rust-lld.exe"
$env:PYO3_USE_RAW_DYLIB = "0"
$env:RUSTFLAGS = "-L native=$py\libs"
maturin build --release
python -m pip install --force-reinstall target/wheels/qmemory_fast-0.1.0-cp311-abi3-win_amd64.whl
```

On a normal Windows developer machine with the MSVC Rust target, the default
`maturin build --release` path is the safer choice. `maturin develop --release`
also works inside a virtualenv.

## Enable

```powershell
$env:QMEMORY_FAST = "1"
qmemory search "PB 分位"
```

`recall.py` reads `QMEMORY_FAST` at import time. Unset it (or set it to `0`) to
force the pure-Python path. If the extension is missing, setting the variable
falls back to Python.

## Measured on this machine

Dataset: the 1522-node `dsh-memory-qmemory.db`; 8 queries; warm Python token
cache and warm Rust token cache.

| Path | Python | Rust | Speedup |
|---|---:|---:|---:|
| `text_scores` warm, median | 143 ms | 34 ms | **4.2×** |
| `recall.recall` warm, median | 190 ms | 95 ms | **2.0×** |

The Rust path is a token-ID interner + cached field token IDs, so warm scoring
does not clone token `String`s. It does not accelerate SQLite reads, browser
graph rendering, process startup, or the Python object construction around
`recall.recall`.

Reproduce the direct-scoring numbers with:

```bash
python rust/qmemory_fast/bench.py --db path/to/qmemory.db
```

## Design notes

- Input must be the same list of node dicts as `recall.text_scores`: `key`,
  `trigger`, `title`, `claim`, `body`.
- Tokenization intentionally mirrors `qmemory.core.util.tokenize`: ASCII word
  runs of length ≥ 2, CJK bigrams, single CJK characters kept.
- Scores are rounded to 6 decimals to match the Python implementation.
- The extension is not part of the qMemory wheel and is not required by the
  default test suite or runtime.
