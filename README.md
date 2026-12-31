# Proyecto Grupal 3D · Diseño de Departamentos (`departamentos-3d`)

Repositorio unificado del levantamiento arquitectónico, maquetas limpias en **Blender 5.3** y visores web interactivos (**3D / Plano 2D / Caminar WASD / Regla de medición**) para el **2do Piso** y el **3er Piso**.

## Estructura del repositorio

```text
departamentos-3d/
├── index.html              # Portal web principal para saltar entre 2do Piso y 3er Piso
├── README.md               # Guía de trabajo en equipo y convenciones de Git
├── piso-2-3d/              # 2do Piso (20.00 m × 5.00 m, Alt. 2.37 m · Maqueta Real Verificada)
│   ├── build_model.py      # Extractor 1:1 desde Blender hacia GLB / JSON / Blend limpio
│   ├── piso-limpio.blend   # Escena limpia de Blender 5.3 (9 colecciones arquitectónicas)
│   ├── piso-limpio.glb     # Modelo GLTF 2.0 multi-material por capas
│   ├── piso-limpio.json    # Geometría optimizada para el visor web
│   ├── piso_cpu.bin        # Malla fantasma de referencia del escaneo
│   └── index.html          # Visor interactivo del 2do Piso
└── piso-3-3d/              # 3er Piso (4.76 m × 20.59 m, Alt. 2.75 m · Propuesta 2 Minidepartamentos)
    ├── build_model.py      # Generador paramétrico del 3er Piso y propuesta de 2 minidepartamentos
    ├── render_tour.py      # Script de recorrido cinematográfico EEVEE (1080p 30fps)
    ├── piso-limpio.blend   # Escena limpia de Blender 5.3
    ├── piso-limpio.glb     # Modelo GLTF 2.0 por capas
    ├── piso-limpio.json    # Geometría optimizada para el visor web
    ├── piso_cpu.bin        # Malla fantasma de referencia del escaneo
    └── index.html          # Visor interactivo del 3er Piso con botón 🎬 Paseo Guiado
```

## Cómo abrir el visor completo en local

Desde la raíz del repositorio (`departamentos-3d/`):

```bash
python3 -m http.server 8766 --bind 127.0.0.1
```

Luego abre en el navegador:
- **Portal general:** `http://127.0.0.1:8766/`
- **2do Piso directo:** `http://127.0.0.1:8766/piso-2-3d/`
- **3er Piso directo:** `http://127.0.0.1:8766/piso-3-3d/`

*(También funciona directamente al activar **GitHub Pages** sobre la rama `main`).*

## Flujo de trabajo en grupo (Convención de ramas Git)

Para trabajar propuestas en paralelo manteniendo siempre los cascos limpios en el primer commit:

- **`main`** (commit inicial con tag `v0-casco-base`): Contiene los cascos/maquetas base limpios del **2do Piso** y del **3er Piso**. Aquí solo se integran mediante `merge` las propuestas definitivas que el grupo apruebe.
- **Ramas por piso y propuesta (`p2/*` y `p3/*`):**
  - Para propuestas en el **2do piso**, crear ramas desde la base con prefijo `p2/` (ej. `git checkout -b p2/propuesta-familiar main`).
  - Para propuestas en el **3er piso**, crear ramas desde la base con prefijo `p3/` (ej. `git checkout -b p3/2-minidepartamentos main`).
  - Si en el futuro `main` ya avanzó tras aprobar alguna propuesta y se desea probar otra alternativa desde el casco vacío original, basta crear la rama desde el tag inicial: `git checkout -b p3/otra-propuesta v0-casco-base`.

## Archivos crudos pesados (`.gitignore`)

Los archivos pesados de escaneo crudo (`.dxf` >100 MB, `.glb` crudos de Polycam, `piso2_maqueta.blend` con escaneo incrustado y renders `.mp4`) están ignorados en `.gitignore` para mantener el repositorio rápido y liviano (~6 MB). Para compartirlos con el grupo en GitHub, se recomienda adjuntarlos en la sección **Releases** del repositorio.
