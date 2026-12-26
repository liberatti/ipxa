---
description: Block malicious traffic at the edge with native Apache mod_lua and OpenResty / Nginx Lua hooks.
---

# Edge Server Hooks

IPXA includes native Lua middleware hooks for **Apache (`mod_lua`)** and **OpenResty / Nginx** to intercept malicious IPs at the edge with sub-millisecond overhead.

## Request Flow

1. **Edge Request Interception**: Every incoming connection is checked against local in-memory shared dict cache and IPXA core endpoints before reaching application workers.
2. **Dynamic RBL & Bypass Scoring**: IPs are evaluated against custom allowlists, verified bots, and 20+ threat feeds to compute a weighted `risk_score`.
3. **Standardized JSON Error Handlers**: Blocked requests receive a clean JSON payload with a unique `request_id` for observability and auditing:

```json
{
  "error": "Forbidden",
  "status": 403,
  "request_id": "b10ed3a6f76ad62a75a956ce3e922336",
  "message": "ipxa [block/risk-score]: 172.20.0.1 risk_score=14"
}
```

## Server Configurations

::: code-group

```apache [Apache (mod_lua)]
<VirtualHost *:80>
    ServerName example.com
    DocumentRoot /var/www/html

    # IPXA Access Control Hook
    LuaHookAccessChecker /etc/httpd/lua/ipxa.lua ip_info_check

    # IPXA JSON Error Handler
    Alias /errors /etc/httpd/lua/errors.lua
    <Location /errors>
        SetHandler lua-script
    </Location>
    ErrorDocument 403 /errors
</VirtualHost>
```

```nginx [OpenResty / Nginx]
http {
    lua_package_path "/usr/local/openresty/lualib/ipxa/?.lua;;";
    lua_shared_dict ip_cache 10m; # In-memory caching

    server {
        listen 80;
        error_page 403 /lua-error;

        location / {
            access_by_lua_file /usr/local/openresty/lualib/ipxa/ip_info_check.lua;
        }

        location = /lua-error {
            internal;
            content_by_lua_file /usr/local/openresty/lualib/ipxa/errors.lua;
        }
    }
}
```

:::
