# Proyecto 3D · Diseño de Departamentos (3er Piso)

Laboratorio 3D interactivo por capas para experimentar con distribuciones de departamentos/minidepartamentos a escala real a partir del escaneo de Polycam (`4.76 m × 20.59 m` interiores libres, ~98 m²).

## Estructura del repositorio
- `build_model.py`: Script generador paramétrico del modelo arquitectónico limpio y las propuestas de diseño.
- `piso-limpio.glb`: Modelo 3D GLTF 2.0 separado por capas/nodos (`Piso`, `Muros_Perimetrales`, `Columnas`, `Tragaluces`, `Escalera`, `Techo`, y futuras capas de muros/muebles).
- `piso-limpio.blend`: Escena nativa de Blender 5.3 sincronizada con `piso-limpio.glb`.
- `piso-limpio.json`: Geometría optimizada por capas para el visor web.
- `index.html` + `three.min.js`: Visor interactivo 3D / Plano 2D / Recorrido en 1ra persona con regla de medición.
- `12_30_2026.png` y `piso_cpu.bin`: Blueprint 2D y malla ligera de referencia del escaneo original.

## Cómo abrir el visor local
Desde la raíz del repositorio (`departamentos-3d/`):
```bash
python3 -m http.server 8766 --bind 127.0.0.1
# Abrir http://127.0.0.1:8766/piso-3-3d/
```

## Convención de versiones (Git)
- Tag `v0-casco-base` (commit inicial en `main`): Casco estructural limpio verificado (muros, 12 columnas simétricas, 2 tragaluces, escalera y fachada en U), sin divisiones interiores.
- Cada propuesta se desarrolla en su propia rama `p3/*` (ej. `p3/2-minidepartamentos`) creada a partir de la base, y solo se hace `merge` a `main` cuando el diseño queda aprobado.
