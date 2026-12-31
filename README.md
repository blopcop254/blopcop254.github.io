# Dickens Oduor — Interactive 3D Data Science/Analytics Portfolio

An interactive, web-ready 3D studio apartment portfolio built in **Blender 4.4** and rendered in **Three.js**, showcasing SQL, Power BI, Google Sheets / Excel, and Python/ML projects.

**Live site:** https://blopcop254.github.io/

![Overview of the 3D Portfolio Studio](renders/overview.png)

## Explore the Zones

| Zone | Camera Marker | Interactive Objects |
|---|---|---|
| **Living / Welcome Area** | `CAM_LivingRoom` | `INTERACTIVE_Welcome_Frame`, `INTERACTIVE_CV_Tablet`, `INTERACTIVE_GitHub_Sign` |
| **Analytics Study Desk** | `CAM_AnalyticsDesk` | `INTERACTIVE_Monitor_PowerBI`, `INTERACTIVE_Monitor_SQL`, `INTERACTIVE_Laptop_Excel` |
| **Python & ML Corner** | `CAM_MLCorner` | `INTERACTIVE_Whiteboard_ML`, `INTERACTIVE_Server_Tower` |
| **Achievements Shelf** | `CAM_TrophyShelf` | `INTERACTIVE_Trophy_Hackathon`, `INTERACTIVE_Cert_Frame_ALX` |

## Featured Projects Linked Inside

- **Power BI:** [maji-ndogo-power-BI](https://github.com/blopcop254/maji-ndogo-power-BI) — Three-stage Maji Ndogo water survey & improvement funds tracker (`Final dashboard.png` embedded directly on the left monitor)
- **SQL (MySQL):** [maji-ndogo](https://github.com/blopcop254/maji-ndogo) — ~60,000-record survey investigation, cleaning, audit cross-check, and repair plan
- **Spreadsheets:** [Access-to-water-200-2020-](https://github.com/blopcop254/Access-to-water-200-2020-) & [water-access-2020](https://github.com/blopcop254/water-access-2020) — Regional ARC trends and global 2020 distribution EDA (bubble chart embedded on the laptop screen)
- **Python / ML:** [python-first-project](https://github.com/blopcop254/python-first-project)

## Repository Structure

```text
├── index.html               # Interactive Three.js viewer (camera lerp, raycasting, project cards)
├── portfolio_house.glb      # Web-ready GLB export (~1.83 MB, 27,956 tris, embedded textures)
├── portfolio_house.blend    # Editable Blender 4.4 scene source
├── camera_markers.json      # Blender Z-up & Three.js Y-up camera markers + interactive bounds
├── build_portfolio_scene.py # Reproducible Blender bpy script that builds & exports the scene
├── generate_textures.ps1    # Generates UI textures for screens, poster, whiteboard, certificate
├── textures/                # Screen & frame textures (including real repo charts)
└── renders/                 # Blender EEVEE Next preview renders
```

## Updating the Portfolio

1. **Edit project links, bio, or CV button:** Update `INTERACTIVE_INFO` inside [`index.html`](index.html) and push to `main` — GitHub Pages redeploys automatically.
2. **Edit the 3D room:** Open [`portfolio_house.blend`](portfolio_house.blend) in Blender 4.4 (or edit [`build_portfolio_scene.py`](build_portfolio_scene.py) and run headless):
   ```powershell
   & "C:\Program Files\Blender Foundation\Blender 4.4\blender.exe" --background --python build_portfolio_scene.py
   ```
3. **Preview locally:**
   ```powershell
   python -m http.server 8080
   ```
   Then open `http://localhost:8080/`.

## Connect

- **GitHub:** [github.com/blopcop254](https://github.com/blopcop254)
- **LinkedIn:** [dickens-oduor-9928453b2](https://www.linkedin.com/in/dickens-oduor-9928453b2/)
