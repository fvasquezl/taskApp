# 📮 Guía de Uso de Postman - Task Management API

Guía completa para usar Postman con la API de gestión de tareas.

---

## 📥 Importar Colección y Entorno

### 1. Importar la Colección

1. Abre Postman
2. Click en **Import** (arriba a la izquierda)
3. Click en **Upload Files**
4. Selecciona: `/home/fvasquez/Code/FastApi/tasks/postman_collection.json`
5. Click **Import**

✅ Ahora tienes la colección "FastAPI Task Management" con 20+ requests

### 2. Importar el Entorno

1. En Postman, click en **Import** nuevamente
2. Selecciona: `/home/fvasquez/Code/FastApi/tasks/postman_environment.json`
3. Click **Import**

✅ Ahora tienes el entorno "Task Management - Local"

### 3. Activar el Entorno

1. En la esquina superior derecha, hay un dropdown que dice "No Environment"
2. Selecciona **Task Management - Local**

✅ Listo! Ahora todas las requests usarán las variables del entorno

---

## 🔑 Configuración de Autenticación Automática

La colección está configurada para usar autenticación automática:

### Cómo Funciona

1. Haces login con el request "Login (JSON)"
2. El script automáticamente guarda el token en la variable `{{access_token}}`
3. Todos los demás requests lo usan automáticamente

### Ver el Script

En el request "Login (JSON)", ve a la pestaña **Tests** y verás:

```javascript
if (pm.response.code === 200) {
    var jsonData = pm.response.json();
    pm.environment.set("access_token", jsonData.access_token);
    console.log("Token guardado:", jsonData.access_token);
}
```

Esto guarda el token automáticamente cuando haces login exitoso.

---

## 🚀 Workflow Recomendado

### Primera Vez

1. **Register User** - Crea tu usuario (solo una vez)
2. **Login (JSON)** - Obtén tu token (el script lo guarda automáticamente)
3. **Get Current User** - Verifica que estés autenticado

### Uso Diario

1. **Login (JSON)** - Obtén nuevo token (expira en 1 hora)
2. Usa cualquier otro endpoint - el token se usa automáticamente

---

## 📋 Estructura de la Colección

```
FastAPI Task Management/
├── Authentication/
│   ├── Register User
│   ├── Login (JSON) ⭐
│   ├── Login (Form Data - OAuth2)
│   └── Get Current User
├── Tasks/
│   ├── List Tasks
│   ├── List Tasks (Filtered)
│   ├── List Tasks (Paginated)
│   ├── Create Task
│   ├── Get Task by ID
│   ├── Update Task
│   ├── Delete Task
│   ├── Assign Task to User
│   └── Unassign Task
├── Users (Admin)/
│   ├── List Users
│   ├── Get User by ID
│   └── Assign Roles to User
├── Roles/
│   ├── List Roles
│   ├── Get Role by ID
│   └── Create Role (Admin)
└── Health Check
```

---

## 🎯 Ejemplos de Uso

### Ejemplo 1: Registro y Login

**Paso 1**: Register User
```
POST /auth/register

Body:
{
  "name": "Tu Nombre",
  "email": "tu@email.com",
  "password": "SecurePass123!"
}
```

**Paso 2**: Login (JSON)
```
POST /auth/login-json

Body:
{
  "email": "tu@email.com",
  "password": "SecurePass123!"
}
```

✅ El token se guarda automáticamente

**Paso 3**: Get Current User
```
GET /auth/me

(No necesitas configurar nada, usa el token automáticamente)
```

---

### Ejemplo 2: Trabajar con Tareas

**Paso 1**: List Tasks
```
GET /tasks
```

Verás todas las tareas que puedes ver según tus permisos.

**Paso 2**: Create Task (necesitas permisos)
```
POST /tasks

Body:
{
  "title": "Mi nueva tarea",
  "description": "Descripción aquí",
  "assigned_to_id": 3
}
```

**Paso 3**: Update Task
```
PATCH /tasks/1

Body:
{
  "status": "in_progress"
}
```

---

### Ejemplo 3: Filtrar Tareas

La colección incluye ejemplos pre-configurados:

**List Tasks (Filtered)** - Tareas pendientes asignadas a mí:
```
GET /tasks?filter[status]=todo&filter[assigned_to]=me
```

**List Tasks (Paginated)** - Primera página, 5 items:
```
GET /tasks?page[number]=1&page[size]=5
```

---

## 🔧 Variables del Entorno

La colección usa estas variables:

| Variable | Descripción | Valor por Defecto |
|----------|-------------|-------------------|
| `{{base_url}}` | URL base de la API | `http://localhost:8000/api/v1` |
| `{{access_token}}` | Token JWT | (se guarda automáticamente al hacer login) |

### Ver/Editar Variables

1. Click en el ícono de ojo 👁️ (arriba a la derecha)
2. Click en "Task Management - Local"
3. Edita si necesitas cambiar la URL base

---

## 🎨 Personalizar Requests

### Cambiar el ID de Usuario

En "Assign Roles to User", cambia el `5` en la URL:
```
/users/5/roles  →  /users/TU_ID/roles
```

### Cambiar Filtros

En "List Tasks (Filtered)", modifica los query params:
```
?filter[status]=todo          → ?filter[status]=in_progress
?filter[assigned_to]=me       → ?filter[assigned_to]=3
```

### Agregar Más Filtros

Puedes combinar filtros:
```
?filter[status]=todo&filter[search]=notificaciones&sort=-created_at
```

---

## ⚙️ Autenticación Manual (Si Prefieres)

Si no quieres usar la autenticación automática de la colección:

### Opción 1: Por Request

1. Ve al request específico
2. Pestaña **Authorization**
3. Type: `Bearer Token`
4. Token: Pega tu token

### Opción 2: Por Header

1. Pestaña **Headers**
2. Key: `Authorization`
3. Value: `Bearer tu_token_aqui`

---

## 🧪 Usuarios de Prueba

Usa estos usuarios pre-creados:

| Email | Password | Role | Permisos |
|-------|----------|------|----------|
| admin@example.com | Admin123! | Admin | Todos ✅ |
| manager@example.com | Manager123! | Manager | create, assign, delete ✅ |
| developer@example.com | Developer123! | Member | Ninguno ❌ |
| fvasquez@example.com | SecurePass123! | Member | Ninguno ❌ |

---

## 💡 Tips y Trucos

### 1. Guardar Respuestas

Click en **Save Response** para guardar ejemplos de respuestas exitosas.

### 2. Ver Console de Postman

View → Show Postman Console (Alt+Ctrl+C) para ver:
- El token guardado
- Errores detallados
- Headers enviados

### 3. Tests Automáticos

Agrega scripts en la pestaña **Tests** para validar respuestas:

```javascript
// Verificar status code
pm.test("Status code is 200", function () {
    pm.response.to.have.status(200);
});

// Verificar estructura JSON:API
pm.test("Response is JSON:API format", function () {
    var jsonData = pm.response.json();
    pm.expect(jsonData).to.have.property('data');
});
```

### 4. Variables Globales

Para usar el mismo token en múltiples colecciones:
- Usa `pm.globals.set("access_token", token)` en lugar de `pm.environment.set()`

---

## ⚠️ Troubleshooting

### Token Expirado

**Error**: `401 Unauthorized - Token has expired`

**Solución**:
1. Ejecuta nuevamente el request "Login (JSON)"
2. El token se actualizará automáticamente

### No Tengo Permisos

**Error**: `403 Forbidden - You don't have permission`

**Solución**:
1. Login como admin
2. Ejecuta "Assign Roles to User" para asignarte el rol "Manager" (id=2)

### Variable No Definida

**Error**: `{{access_token}} not defined`

**Solución**:
1. Verifica que el entorno "Task Management - Local" esté activo
2. Ejecuta "Login (JSON)" para generar el token

---

## 📊 Estados de Tareas

| Estado | Descripción |
|--------|-------------|
| `todo` | Pendiente |
| `in_progress` | En progreso |
| `done` | Completada |
| `cancelled` | Cancelada |

Usa estos valores en el campo `status` al crear/actualizar tareas.

---

## 🔗 Recursos Adicionales

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **Ejemplos API**: Ver `EJEMPLOS_API.md`
- **Guía Completa**: Ver `PROJECT_COMPLETE.md`

---

## 📝 Exportar Colección

Para compartir o hacer backup:

1. Click derecho en la colección "FastAPI Task Management"
2. Export
3. Selecciona "Collection v2.1"
4. Save

---

**¡Listo para usar Postman como un pro!** 🚀

Si tienes dudas, revisa:
- La documentación interactiva en http://localhost:8000/docs
- Los ejemplos en `EJEMPLOS_API.md`
- La arquitectura en `ARCHITECTURE.md`
