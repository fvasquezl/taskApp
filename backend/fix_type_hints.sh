#!/bin/bash
# Script para corregir todos los problemas de type hints con .id

echo "=========================================="
echo "Corrigiendo Type Hints en Archivos API"
echo "=========================================="
echo ""

# Files to fix
FILES=(
    "/home/fvasquez/Code/FastApi/tasks/app/api/v1/roles.py"
    "/home/fvasquez/Code/FastApi/tasks/app/api/v1/users.py"
    "/home/fvasquez/Code/FastApi/tasks/app/api/v1/tasks.py"
)

for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "Procesando: $(basename $file)..."

        # Backup
        cp "$file" "${file}.backup"

        # Replace str(x.id) with str(int(x.id))
        # But avoid replacing str(int(x.id)) (already fixed)
        sed -i 's/str(\([a-z_]*\.id\))/str(int(\1))/g' "$file"
        sed -i 's/str(int(int(/str(int(/g' "$file"  # Fix double int()

        # Replace {x.id} in f-strings with {int(x.id)}
        # This is trickier, we'll do it for common patterns
        sed -i 's/{\([a-z_]*\.id\)}/{int(\1)}/g' "$file"
        sed -i 's/{int(int(/{int(/g' "$file"  # Fix double int()

        # Replace "id": x.id with "id": int(x.id) in dicts
        sed -i 's/"id": \([a-z_]*\.id\)/"id": int(\1)/g' "$file"
        sed -i 's/"id": int(int(/"id": int(/g' "$file"  # Fix double int()

        echo "  ✓ Corregido"
    else
        echo "  ⚠ No existe: $file"
    fi
done

echo ""
echo "=========================================="
echo "Corrección completada"
echo "=========================================="
echo ""
echo "Archivos procesados:"
for file in "${FILES[@]}"; do
    if [ -f "$file" ]; then
        echo "  - $(basename $file)"
    fi
done
echo ""
echo "Se crearon backups con extensión .backup"
echo ""
