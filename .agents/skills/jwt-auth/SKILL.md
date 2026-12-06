---
name: jwt-auth
description: Use when working on Linkon JWT authentication, password hashing, RBAC authorities, login/register screens, or token refresh flows.
---

# JWT Authentication & RBAC

1. Read `.agents/rules/wireguard-and-auth.md` and `.agents/rules/secure-development.md`.
2. Inspect `middleware/jwt_manager.py`, `middleware/base_controller.py`,
   `api/services/auth_service.py`, `api/controller/auth_controller.py`, and
   `api/model/auth_model.py` before making backend changes.
3. Always issue and verify tokens through `JWTManager` (`middleware/jwt_manager.py`)
   and hash passwords with `bcrypt`. Never skip signature, expiration, or audience
   verification.
4. Enforce endpoint authorization with `@has_any_authority(...)` and keep `authorities`
   and `role` claims consistent across backend and frontend (`web/app/services/auth.service.ts`).
5. Validate Python syntax (`python3 -m py_compile`) and frontend build (`npm run build`
   in `web/`) after changes.
