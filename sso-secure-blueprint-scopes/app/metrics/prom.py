from prometheus_client import Counter, Histogram

logins_total = Counter("sso_logins_total", "Total de intentos de login", ["result"])
logins_latency = Histogram("sso_login_latency_ms", "Latencia login (ms)")

password_change_total = Counter("sso_password_change_total", "Cambios de password", ["result"])
