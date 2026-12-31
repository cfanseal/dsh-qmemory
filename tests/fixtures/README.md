# 测试固定件

- `tls_cert.pem` / `tls_key.pem`：仅用于 `tests/test_sync.py` 的本地 TLS 测试。
- 自签名、CN=localhost、SAN=127.0.0.1，有效期 2026-01-01 到 2035-12-30。
- 这是公开的测试私钥，不得用于任何真实环境。
