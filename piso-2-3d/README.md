# Proyecto 3D · 2do Piso (`piso2_maqueta`)

Visor interactivo 3D / Plano 2D / Recorrido en 1ra persona generado **1:1 a partir de `piso2_maqueta.blend`** (`20.00 m × 5.00 m`, altura de muros `2.37 m`, vigas a `2.17 m`), respetando al milímetro todas las divisiones, muros, columnas, vigas, puertas, ventanas, tragaluces, pisos limpios y escalera superpuesta (bajada al 1er piso y subida al 3er piso).

## Ambientes reales verificados
- **Ambiente A (`17.0 m²`):** Fondo oeste con **Tragaluz** (`0.90 m × 0.90 m`), vano abierto hacia Habitación B y ventana interior hacia Dormitorio C.
- **Habitación B (`6.4 m²`):** Ingreso desde el corredor norte y conexión hacia Ambiente A.
- **Dormitorio C (`9.2 m²`):** Ingreso desde el corredor central y ventana interior hacia Ambiente A.
- **Baño (`3.8 m²`) + Tragaluz Sur (`1.31 m × 0.73 m`):** Ventilación alta hacia el pozo de luz sur (compartido con ventana alta hacia la Sala).
- **Sala (`29.8 m²`):** Salón central amplio con columna estructural interior (`Columna_3_Central_Sala`) y vigas transversales vistas.
- **Pasillo (`4.2 m²`) + Escaleras (`Baja 1ro / Sube 3ro`):** Tramos superpuestos en la crujía norte-este (`3.60 m × 1.25 m`) con pasillo lateral plano.
- **Dormitorio E (`10.7 m²`):** Frente este con puerta al pasillo y ventana exterior a la calle.

## Archivos principales
- `piso2_maqueta.blend`: Archivo maestro de Blender con las 9 colecciones arquitectónicas + `99_Referencia_escaneo`.
- `piso-limpio.blend` / `piso-limpio.glb`: Modelo arquitectónico limpio sincronizado 1:1 sin el escaneo crudo pesado.
- `build_model.py`: Script de Blender/Python que exporta `piso-limpio.glb`, `piso-limpio.json`, `piso-limpio.blend` y `piso_cpu.bin` directamente desde `piso2_maqueta.blend`.
- `index.html` + `three.min.js`: Visor interactivo por capas (`01` a `10`) con regla de medición (`M`) y verificación contra escaneo (`piso_cpu.bin`).

## Cómo abrir el visor local
```bash
python3 -m http.server 8766 --bind 127.0.0.1
# Abrir http://127.0.0.1:8766/
```
