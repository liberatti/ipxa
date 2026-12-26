---
description: Bloqueie tráfego malicioso na borda com hooks Lua nativos para Apache mod_lua e OpenResty / Nginx.
---

# Hooks de Servidor na Borda

O IPXA inclui hooks de middleware nativos em Lua para **Apache (`mod_lua`)** e **OpenResty / Nginx** para interceptar IPs maliciosos na borda com sobrecarga sub-milissegundo.

## Fluxo da Requisição

1. **Interceptação na Borda**: cada conexão recebida é verificada contra o cache em memória local (shared dict) e endpoints do IPXA antes de atingir os workers da aplicação.
2. **Pontuação Dinâmica de RBL & Bypass**: IPs são avaliados contra allowlists customizadas, bots verificados e mais de 20 feeds de ameaças para calcular o `risk_score` ponderado.
3. **Respostas de Erro JSON Padronizadas**: requisições bloqueadas recebem um payload JSON limpo com um `request_id` único para observabilidade e auditoria:

```json
{
  "error": "Forbidden",
  "status": 403,
  "request_id": "b10ed3a6f76ad62a75a956ce3e922336",
  "message": "ipxa [block/risk-score]: 172.20.0.1 risk_score=14"
}
```

## Configurações de Servidor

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
    lua_shared_dict ip_cache 10m; # Cache em memória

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
