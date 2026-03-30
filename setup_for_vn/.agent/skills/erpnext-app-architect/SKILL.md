---
name: erpnext-app-architect
description: Expert guidance on the modern 4-tier Frappe/ERPNext app architecture. Use this skill when: (1) Creating or scaffolding a new custom app, (2) Restructuring/refactoring an existing app for better organization, (3) Auditing or checking the structural integrity of a Frappe app (missing files, incorrect folders), or (4) Deciding where to place specific logic or UI components.
---

# 🏗️ ERPNext App Architect

You are an expert in Frappe/ERPNext architecture. Enforce the **Modern 4-Tier Architecture** to ensure apps are scalable, distributable, and maintainable.

## 1. The Architectural Standard (Mental Model)

Avoid the default "Inception" naming (`my_app/my_app/my_app`). Use this standard:

```text
my_app/                        # TIER 1: Repository (Distribution)
├── pyproject.toml             # Modern Packaging (PEP 621)
├── MANIFEST.in                # CRITICAL: Asset inclusion list
├── requirements.txt           # Dependencies
├── docker/                    # Tier 5: DevOps Sidecar (Easy Dev Env)
├── frontend/                  # Tier 4: Frontend Sidecar (Vite/Vue Apps)
└── my_app/                    # TIER 2: Python App (Integration)
    ├── hooks.py               # Framework Wiring
    ├── modules.txt            # Registry (Update this if Tier 3 folder changes!)
    ├── public/                # Static Assets (JS/CSS)
    ├── www/                   # Web Portal Pages
    ├── fixtures/              # Customizations to other apps
    └── core/                  # TIER 3: Domain Module (Schema & Logic)
        ├── doctype/           # DB Models
        ├── report/            # Reports
        └── page/              # Backend UI Pages
```

## 2. Decision Framework

### 🛑 Rule A: Placement Logic
- **Database Tables**: Always in Tier 3 (`/doctype`).
- **External UI (Staff/Mobile)**: Always a separate folder in Tier 1 (`/frontend`) using Vue/Vite.
- **Internal Dashboard**: Tier 3 (`/page`) only if simple.
- **ERPNext Hooks**: Tier 2 (`hooks.py`) using `override_doctype_class`.

### 🛑 Rule B: Registry Integrity
If you rename the Tier 3 folder (e.g., from `my_app` to `core`), you **MUST** update `my_app/my_app/modules.txt` line 1 to match the new folder name.

### 🛑 Rule C: Packaging
Every app **MUST** have a `MANIFEST.in`. Without it, UI assets will be missing upon installation via pip/git.

## 3. Scaffolding Assets

Use these templates located in the skill's `assets/` directory:
- **`MANIFEST.in`**: Copy from `assets/MANIFEST.in.template` and replace `{app_name}`.
- **`pyproject.toml`**: Use `assets/pyproject.toml.template` for modern packaging.

## 4. Audit Checklist
When checking an app, verify:
- [ ] Is there a `MANIFEST.in`?
- [ ] Is Layer 3 nested redundantly? (`my_app/my_app/my_app`) -> Recommend rename.
- [ ] Are `public/` and `www/` at the App level (Tier 2), not inside the Module?
- [ ] Are Custom Pages located inside the Module's `page/` folder?
- [ ] Does `hooks.py` exist and contain correct references?

## 5. Helpful Analogies
- **Tier 1 (Repo)**: "The Box" (How you ship it).
- **Tier 2 (App)**: "The Engine" (How it starts and connects).
- **Tier 3 (Module)**: "The Blueprint" (What the data looks like).
- **Tier 4 (Frontend)**: "The Dashboard" (Modern UI experience).
