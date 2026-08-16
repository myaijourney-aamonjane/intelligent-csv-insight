# Implementation Plan - User Authentication & Project Workspaces

Implement user authentication (JWT) and multi-workspace project isolation as requested in proposal #5 of [propostas_proximas_melhorias.md](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/planos/propostas_proximas_melhorias.md).

## Proposed Changes

### Backend Database & Security
#### [MODIFY] [models/__init__.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/models/__init__.py)
- Add `User` model (`email`, `full_name`, `hashed_password`, `is_active`).
- Add `Workspace` model (`name`, `description`, `owner_id`).
- Add `workspace_id` column to [Dataset](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/services/api.ts#9-22) model.

#### [NEW] [security.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/core/security.py)
- JWT encoding/decoding utilities using `PyJWT`.
- Password hashing using `passlib[bcrypt]`.
- FastAPI dependency `get_current_user`.

#### [NEW] [auth.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/routers/auth.py)
- `POST /api/auth/register`: Register user & auto-create default workspace.
- `POST /api/auth/login`: Validate credentials, return JWT access token.
- `GET /api/auth/me`: Get current authenticated user profile.

#### [NEW] [workspaces.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/routers/workspaces.py)
- `GET /api/workspaces`: List workspaces for user.
- `POST /api/workspaces`: Create new workspace.

#### [MODIFY] [main.py](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/backend/app/main.py)
- Include `auth.router` and `workspaces.router`.

### Frontend
#### [NEW] [AuthContext.tsx](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/contexts/AuthContext.tsx)
- React context maintaining user, active token, workspace state, login, register, and logout.

#### [NEW] [Login.tsx](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/pages/Login.tsx)
- Modern Login & Register tabbed UI page with Synthesized Intelligence aesthetic.

#### [MODIFY] [api.ts](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/services/api.ts)
- Add Axios interceptor attaching `Authorization: Bearer <token>`.
- Add auth and workspace API calls.

#### [MODIFY] [AppShell.tsx](file:///d:/Projectos/I2A2/Labs/CSV%20Insight%20AI/frontend/src/layouts/AppShell.tsx)
- Add Workspace Selector dropdown & User avatar menu in header.

## Verification Plan

### Automated & Manual Verification
- Test user registration and default workspace auto-creation.
- Test JWT login and protected endpoint authorization.
- Verify workspace switcher in header and dataset workspace filtering.
- Run `npm run build` in frontend.
