# Hyprland Layout Manager (DMS Plugin)

[![Hyprland](https://img.shields.io/badge/Hyprland-0.50%2B-blue?logo=wayland&logoColor=white)](https://hyprland.org)
[![DankMaterialShell](https://img.shields.io/badge/DMS-Plugin-purple?logo=material-design&logoColor=white)](https://github.com/AvengeMedia/DankMaterialShell)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Version](https://img.shields.io/badge/version-1.3.1-green.svg)](plugin.json)

A visual layout switcher, cycle rotator, and window management plugin for **Hyprland** in **DankMaterialShell (DMS)**, bringing the versatile layout workflow of MangoWM into Hyprland with native Material Design aesthetics.

> [!NOTE]
> **Plugin ID & Repository Name**: This plugin is identified as `hyprWorkspaceManager` (repository: `dms-hypr-workspace-manager`). Originally conceived as a workspace switcher, from v1.2.0 onwards it evolved into a dedicated **Hyprland Layout Manager** to deliver robust dynamic layout rotation, wireframe previews, and focused window state management.

![Desktop Overview](assets/desktop-preview.png)

---

## 🎯 Features

- **Visual Layout Popout**: Interactive popout grid showing live wireframe schematics of **9 Hyprland layouts** (including built-in **`Scrolling`** / external **`Scroller`**).
- **Per-Workspace or Global Scope**: Apply layouts independently to each workspace via `hl.workspace_rule` (automatically restored on `hyprctl reload`) or globally across all workspaces.
- **Big-Area Window Rotation & Promotion (Opt-in, Hyprland Lua 0.57+)**:
  - **Quick Action Controls**: **Roll Prev**, **Promote**, and **Roll Next** directly inside the popout for `master` and `dwindle` layouts.
  - **3-Finger Sideways Swipe**: Optionally rotate windows through the big area every ~100 px of travel (left = next, right = previous).
  - **Click-to-Promote**: Optionally promote a clicked small tiled window into the big area without hover ping-pong under `input:follow_mouse = 1` (skips bar/desktop clicks).
  - **Alt+Tab Big-Area Rotation**: Optional keybind to roll windows through the main slot.
  - Standalone Lua module available in [`assets/big_area.lua`](assets/big_area.lua) (also includes `focus_and_promote(dir)` for keyboard navigation).
- **Smooth Popout Scrolling**: Integrated custom scrollbar and mouse-wheel support (`WheelHandler`) ensuring all cards and controls are accessible on any screen resolution.
- **DankBar Status Pill**: Displays the active layout icon and mnemonic code (e.g., `DW`, `T`, `CT`, `M`, `RT`) directly in your bar.
- **Effortless Mouse Controls**:
  - **Left-Click**: Opens the visual layout selector popout.
  - **Right-Click**: Instantly toggles between your current layout and your preferred target (default: `Monocle` / Fullscreen).
  - **Middle-Click**: Instantly toggles a secondary layout (default: `Center Tile`).
  - **Scroll Wheel**: Cycles smoothly through your enabled layout rotation list without index sticking.
- **Quick Action Dock**: Direct toggles for **Float**, **Fullscreen**, **Tabbed Group (Deck)**, and **Dwindle Split Direction** inside the popout.
- **Responsive Multi-Monitor Design**: Automatically calculates proportional dimensions (3-column layout on standard screens, 4-column layout on ultrawide monitors) per display with robust IPC batch querying.
- **Configurable Rotation & Settings**: Customize rotation order, hide unused layouts, set cooldown speeds, and configure quick-toggle targets from the DMS Settings UI.

---

## 📸 Interface Showcase

### Layout Selector Popout
Displays interactive preview cards for each layout mode. The active layout is highlighted with the current DMS accent color.

![Layout Popout](assets/layout-popout.png)

---

## 📐 Supported Layout Modes

| Code | Name | Scope | Description |
| :---: | :--- | :---: | :--- |
| **`T`** | **Tile** | Global | Master window on the left, stack columns on the right (master layout). |
| **`RT`** | **Right Tile** | Global | Master window on the right, stack columns on the left (master layout). |
| **`VT`** | **Vertical Tile** | Global | Master window on top, secondary windows stacked horizontally below (master layout). |
| **`CT`** | **Center Tile** | Global | Master window centered, flanked by left and right stack columns (master layout). |
| **`VF`** | **Vertical Fair** | Global | Master window at the bottom, secondary windows stacked above (master layout). |
| **`DW`** | **Dwindle** | Workspace / Global | Classic Hyprland binary-tree spiral layout (`dwindle`). |
| **`S`** | **Scrolling** | Workspace / Global | Horizontal scrolling columns (auto-detects Hyprland built-in `scrolling` or external `scroller` plugin). |
| **`M`** | **Monocle** | Focused Window | Fullscreen mode toggled on the active window. |
| **`K`** | **Deck** | Focused Window | Tabbed window grouping (deck) toggled on the active window. |

> [!NOTE]
> **Scope & Reload Persistence**: Choose **Per workspace** (default) or **Global** in plugin settings. In Per-workspace mode, layouts apply via `hl.workspace_rule` (Lua) or `workspace = N,layout:...` (classic) and per-workspace master orientations via `layoutmsg orientation*`, and are automatically re-applied on `hyprctl reload`. `Scrolling` is included directly in the scroll-cycle list and can be toggled/reordered like any other layout.

---

## 🚀 How to Use

### From the DankBar Pill
- **Left-Click**: Toggle the layout chooser popout.
- **Right-Click**: Toggle your primary target layout (defaults to **Monocle**). Clicking again restores the previous layout.
- **Middle-Click (Scroll Button)**: Toggle your secondary target layout (defaults to **Center Tile**).
- **Mouse Wheel / Trackpad Scroll**: Cycle forward or backward through your active layout rotation list.

### From the Layout Popout
1. Click on any layout card to switch the desktop layout or toggle fullscreen/deck on the active window.
2. Use the **Quick Actions** dock at the bottom:
   - **Float**: Toggle active window between tiling and floating mode.
   - **Fullscreen**: Toggle fullscreen mode on the active window.
   - **Group**: Group active window into a tabbed group or toggle group lock.
   - **Split**: Toggle split orientation in Dwindle mode.

---

## ⚙️ Configuration (DMS Settings)

Navigate to **DMS Settings (`SUPER + N`) → Plugins → Hyprland Layout Manager**:

1. **Layout scope**: Choose **Per workspace** (uses `workspace_rule` + restores on `hyprctl reload`) or **Global**.
2. **Right-click / Middle-click toggle targets**: Select which layout activates when right-clicking or middle-clicking the bar pill.
3. **Scroll cycle list**: Show/hide (including **Scrolling**) and reorder layouts in the rotation list and popout.
4. **Scroll speed**: Minimum cooldown in milliseconds between scroll steps.
5. **Big-Area Automation (Hyprland Lua 0.57+, Opt-in)**:
   - **3-finger swipe rotates big window** + configurable travel step (`40–250 px`, default `100 px`).
   - **Click small window to promote to big area** (non-consuming `mouse:272`, 1 ms timer, safe with `follow_mouse = 1`).
   - **Alt+Tab rotates big window** in `master` / `dwindle`.
   - For keyboard focus promotion (e.g. `Super+arrows`), you can also load `assets/big_area.lua` directly in `~/.config/hypr/hyprland.lua` and call `big_area.focus_and_promote("l"|"r"|"u"|"d")`.

---

## 🔧 Requirements

- **Hyprland** (tested on 0.50.x through 0.57.0+; fully supports both modern Lua configurations `hyprland.lua` and classic `hyprland.conf` syntax).
- **DankMaterialShell (DMS)** v2.0.0 or higher.
- **Python 3** (used by the lightweight layout helper script `hypr_layout.py`).

---

## 📦 Installation & Setup

1. Clone or copy the repository into your DMS plugins directory:
   ```bash
   git clone https://github.com/WilliamAWSOFTWARE/dms-hypr-workspace-manager.git ~/.config/dms/plugins/hyprWorkspaceManager
   ```
   *(Note: If using legacy symlinks, `~/.config/DankMaterialShell/plugins/hyprWorkspaceManager` also works).*

2. Open **DMS Settings** (`SUPER + N` or via Control Center) → **Plugins** and verify **Hyprland Layout Manager** is enabled.

3. Add the widget to your bar configuration in **DMS Settings → Bar Settings → Right Widgets**, or verify `"hyprWorkspaceManager"` is listed under `rightWidgets` in `~/.config/dms/settings.json`:
   ```json
   {
     "id": "hyprWorkspaceManager",
     "enabled": true
   }
   ```

4. Reload DMS:
   ```bash
   dms restart
   ```

---

<details>
<summary><b>🇪🇸 Documentación en Español (Haz clic para expandir)</b></summary>

### Gestor de Disposiciones de Hyprland (Plugin DMS)

Conmutador visual de layouts, rotador por rueda de ratón y gestor de ventanas para **Hyprland** en **DankMaterialShell (DMS)**, integrando el flujo de trabajo de MangoWM con estética nativa Material Design.

> [!NOTE]
> **ID del Plugin y Nombre del Repositorio**: El plugin se registra como `hyprWorkspaceManager` (repositorio: `dms-hypr-workspace-manager`). Aunque inicialmente fue concebido como gestor de escritorios, a partir de la v1.2.0 evolucionó a un **Layout Manager** enfocado en el intercambio dinámico de disposiciones de ventanas, previsualizaciones esquemáticas y control de estados.

#### Características
- **Popout Visual de Layouts**: Cuadrícula interactiva con esquemas tipo wireframe de 8 disposiciones nativas de Hyprland.
- **Desplazamiento Suave**: Scrollbar vertical personalizada y soporte para rueda de ratón (`WheelHandler`).
- **Pill en DankBar**: Muestra el icono y código mnemotécnico del layout activo (`DW`, `T`, `CT`, `M`, `RT`, etc.).
- **Control con Ratón**:
  - **Clic Izquierdo**: Abre el popout selector.
  - **Clic Derecho**: Alterna el layout preferido (por defecto: `Monocle` / Pantalla Completa).
  - **Clic Central**: Alterna un layout secundario (por defecto: `Center Tile`).
  - **Rueda de Ratón**: Cicla secuencialmente por la lista de layouts habilitados sin saltos bruscos.
- **Barra de Acciones Rápidas**: Alterna flotante (*Float*), pantalla completa (*Fullscreen*), grupo de pestañas (*Group*) y orientación de división (*Split*).

#### Modos de Layout Soportados
| Código | Nombre | Alcance | Descripción |
| :---: | :--- | :---: | :--- |
| **`T`** | **Tile** | Global | Ventana maestra a la izquierda, pila de columnas a la derecha. |
| **`RT`** | **Right Tile** | Global | Ventana maestra a la derecha, pila de columnas a la izquierda. |
| **`VT`** | **Vertical Tile** | Global | Ventana maestra arriba, ventanas secundarias abajo. |
| **`CT`** | **Center Tile** | Global | Ventana maestra al centro, flanqueada por columnas a ambos lados. |
| **`VF`** | **Vertical Fair** | Global | Ventana maestra abajo, ventanas secundarias arriba. |
| **`DW`** | **Dwindle** | Global | Espiral en árbol binario clásica de Hyprland. |
| **`M`** | **Monocle** | Ventana Activa | Modo pantalla completa en la ventana enfocada. |
| **`K`** | **Deck** | Ventana Activa | Agrupación por pestañas (*tabs*) en la ventana enfocada. |

#### Instalación
```bash
git clone https://github.com/WilliamAWSOFTWARE/dms-hypr-workspace-manager.git ~/.config/dms/plugins/hyprWorkspaceManager
dms restart
```

</details>

---

## 💙 Acknowledgments & Credits

- Inspired by and adapted from [DMSMangoWMLayoutManager](https://github.com/omarluq/DMSMangoWMLayoutManager) by **Omar Alani** (licensed under MIT).
- Re-architected and completely engineered with a custom `hyprctl` daemon engine (`hypr_layout.py`) to bring the dynamic layout switching workflow natively to **Hyprland**.

---

## 📄 License

This project is licensed under the [MIT License](LICENSE).
Created with ❤️ for the Linux & Hyprland community by [WilliamAWSOFTWARE](https://github.com/WilliamAWSOFTWARE).
