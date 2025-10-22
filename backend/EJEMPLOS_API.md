# Ejemplos de Uso de la API - FastAPI Task Management

Guía completa con ejemplos usando JSON (el formato más común en aplicaciones modernas).

---

## 🔐 Autenticación

### 1. Registrar Usuario (JSON)

```bash
curl -X POST "http://localhost:8000/api/v1/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Juan Pérez",
    "email": "juan@example.com",
    "password": "MiPassword123!"
  }'
```

**Respuesta** (201 Created):
```json
{
  "data": {
    "type": "users",
    "id": "5",
    "attributes": {
      "name": "Juan Pérez",
      "email": "juan@example.com",
      "created_at": "2025-10-22T13:00:00"
    }
  }
}
```

---

### 2. Login (JSON) ⭐ RECOMENDADO

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login-json" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "juan@example.com",
    "password": "MiPassword123!"
  }'
```

**Respuesta** (200 OK):
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

**Guarda el `access_token`** - lo necesitarás para todas las peticiones siguientes.

---

### 3. Login (Form Data) - Método OAuth2 Estándar

Si prefieres el estándar OAuth2:

```bash
curl -X POST "http://localhost:8000/api/v1/auth/login" \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=juan@example.com&password=MiPassword123!"
```

---

### 4. Obtener Usuario Actual

```bash
# Usa el token que obtuviste del login
TOKEN="eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."

curl -X GET "http://localhost:8000/api/v1/auth/me" \
  -H "Authorization: Bearer $TOKEN"
```

**Respuesta**:
```json
{
  "data": {
    "type": "users",
    "id": "5",
    "attributes": {
      "name": "Juan Pérez",
      "email": "juan@example.com",
      "roles": [{"id": 3, "name": "Member"}],
      "permissions": []
    }
  }
}
```

---

## 📋 Gestión de Tareas

### 5. Crear Tarea

```bash
TOKEN="tu_token_aqui"

curl -X POST "http://localhost:8000/api/v1/tasks" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "title": "Implementar nueva funcionalidad",
    "description": "Agregar sistema de notificaciones",
    "assigned_to_id": 3
  }'
```

**Respuesta** (201 Created):
```json
{
  "data": {
    "type": "tasks",
    "id": "16",
    "attributes": {
      "title": "Implementar nueva funcionalidad",
      "slug": "implementar-nueva-funcionalidad",
      "description": "Agregar sistema de notificaciones",
      "status": "todo",
      "created_at": "2025-10-22T13:00:00"
    },
    "relationships": {
      "created_by": {"data": {"type": "users", "id": "1"}},
      "assigned_to": {"data": {"type": "users", "id": "3"}}
    }
  }
}
```

**Nota**: Solo usuarios con permiso `create_tasks` pueden crear tareas.

---

### 6. Listar Tareas

```bash
TOKEN="tu_token_aqui"

# Listar todas las tareas (que el usuario puede ver)
curl -X GET "http://localhost:8000/api/v1/tasks" \
  -H "Authorization: Bearer $TOKEN"
```

**Con paginación**:
```bash
curl -X GET "http://localhost:8000/api/v1/tasks?page[number]=1&page[size]=10" \
  -H "Authorization: Bearer $TOKEN"
```

**Con filtros**:
```bash
# Solo tareas pendientes
curl -X GET "http://localhost:8000/api/v1/tasks?filter[status]=todo" \
  -H "Authorization: Bearer $TOKEN"

# Solo tareas asignadas a mí
curl -X GET "http://localhost:8000/api/v1/tasks?filter[assigned_to]=me" \
  -H "Authorization: Bearer $TOKEN"

# Buscar en título y descripción
curl -X GET "http://localhost:8000/api/v1/tasks?filter[search]=notificaciones" \
  -H "Authorization: Bearer $TOKEN"
```

**Con ordenamiento**:
```bash
# Ordenar por fecha de creación (descendente)
curl -X GET "http://localhost:8000/api/v1/tasks?sort=-created_at" \
  -H "Authorization: Bearer $TOKEN"

# Ordenar por título (ascendente)
curl -X GET "http://localhost:8000/api/v1/tasks?sort=title" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 7. Ver Detalle de una Tarea

```bash
TOKEN="tu_token_aqui"

curl -X GET "http://localhost:8000/api/v1/tasks/16" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 8. Actualizar Tarea

```bash
TOKEN="tu_token_aqui"

curl -X PATCH "http://localhost:8000/api/v1/tasks/16" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "status": "in_progress",
    "description": "Agregar sistema de notificaciones por email y push"
  }'
```

**Nota**: Solo el creador de la tarea puede actualizarla.

---

### 9. Asignar Tarea a Usuario

```bash
TOKEN="tu_token_aqui"

curl -X PATCH "http://localhost:8000/api/v1/tasks/16/relationships/assigned-to" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "data": {
      "type": "users",
      "id": "4"
    }
  }'
```

---

### 10. Desasignar Tarea

```bash
TOKEN="tu_token_aqui"

curl -X DELETE "http://localhost:8000/api/v1/tasks/16/relationships/assigned-to" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 11. Eliminar Tarea

```bash
TOKEN="tu_token_aqui"

curl -X DELETE "http://localhost:8000/api/v1/tasks/16" \
  -H "Authorization: Bearer $TOKEN"
```

**Nota**: Solo el creador o usuarios con permiso `delete_tasks` pueden eliminar.

---

## 👥 Gestión de Usuarios (Admin)

### 12. Listar Usuarios

```bash
TOKEN="admin_token_aqui"

curl -X GET "http://localhost:8000/api/v1/users" \
  -H "Authorization: Bearer $TOKEN"
```

**Nota**: Requiere permiso `manage_users`.

---

### 13. Ver Usuario Específico

```bash
TOKEN="admin_token_aqui"

curl -X GET "http://localhost:8000/api/v1/users/5" \
  -H "Authorization: Bearer $TOKEN"
```

---

### 14. Asignar Roles a Usuario

```bash
TOKEN="admin_token_aqui"

curl -X POST "http://localhost:8000/api/v1/users/5/roles" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "role_ids": [2]
  }'
```

Esto asigna el rol "Manager" (id=2) al usuario.

---

## 🔑 Gestión de Roles (Admin)

### 15. Listar Roles

```bash
curl -X GET "http://localhost:8000/api/v1/roles"
```

**Nota**: Este endpoint es público.

---

### 16. Crear Rol

```bash
TOKEN="admin_token_aqui"

curl -X POST "http://localhost:8000/api/v1/roles" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Team Lead",
    "description": "Líder de equipo con permisos especiales",
    "permission_ids": [1, 2]
  }'
```

---

### 17. Asignar Rol a Usuario

```bash
TOKEN="admin_token_aqui"

# Asignar rol "Manager" (id=2) a usuario (id=5)
curl -X POST "http://localhost:8000/api/v1/roles/2/users/5" \
  -H "Authorization: Bearer $TOKEN"
```

---

## 🐍 Ejemplos en Python

### Script Completo de Python

```python
import requests

BASE_URL = "http://localhost:8000/api/v1"

# 1. Registrar usuario
def register_user():
    response = requests.post(
        f"{BASE_URL}/auth/register",
        json={
            "name": "María García",
            "email": "maria@example.com",
            "password": "SecurePass123!"
        }
    )
    print("Register:", response.json())
    return response.json()

# 2. Login con JSON
def login():
    response = requests.post(
        f"{BASE_URL}/auth/login-json",
        json={
            "email": "maria@example.com",
            "password": "SecurePass123!"
        }
    )
    data = response.json()
    print("Login:", data)
    return data["access_token"]

# 3. Crear tarea
def create_task(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        f"{BASE_URL}/tasks",
        json={
            "title": "Revisar código",
            "description": "Code review del PR #123"
        },
        headers=headers
    )
    print("Task created:", response.json())
    return response.json()

# 4. Listar tareas
def list_tasks(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(
        f"{BASE_URL}/tasks",
        headers=headers
    )
    data = response.json()
    print(f"Total tasks: {data['meta']['total']}")
    return data

# 5. Actualizar tarea
def update_task(token, task_id):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.patch(
        f"{BASE_URL}/tasks/{task_id}",
        json={"status": "done"},
        headers=headers
    )
    print("Task updated:", response.json())

# Ejecutar
if __name__ == "__main__":
    # register_user()  # Solo una vez
    token = login()
    task = create_task(token)
    tasks = list_tasks(token)
    # update_task(token, task['data']['id'])
```

---

## 📱 Ejemplo en JavaScript/Fetch

```javascript
const BASE_URL = 'http://localhost:8000/api/v1';

// 1. Login
async function login(email, password) {
  const response = await fetch(`${BASE_URL}/auth/login-json`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ email, password }),
  });

  const data = await response.json();
  return data.access_token;
}

// 2. Crear tarea
async function createTask(token, title, description) {
  const response = await fetch(`${BASE_URL}/tasks`, {
    method: 'POST',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({
      title,
      description,
    }),
  });

  return await response.json();
}

// 3. Listar tareas
async function getTasks(token) {
  const response = await fetch(`${BASE_URL}/tasks`, {
    headers: {
      'Authorization': `Bearer ${token}`,
    },
  });

  return await response.json();
}

// 4. Actualizar tarea
async function updateTask(token, taskId, updates) {
  const response = await fetch(`${BASE_URL}/tasks/${taskId}`, {
    method: 'PATCH',
    headers: {
      'Authorization': `Bearer ${token}`,
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(updates),
  });

  return await response.json();
}

// Uso
(async () => {
  try {
    const token = await login('maria@example.com', 'SecurePass123!');
    console.log('Token:', token);

    const task = await createTask(token, 'Mi tarea', 'Descripción aquí');
    console.log('Task created:', task);

    const tasks = await getTasks(token);
    console.log('All tasks:', tasks);

    await updateTask(token, task.data.id, { status: 'done' });
    console.log('Task updated!');
  } catch (error) {
    console.error('Error:', error);
  }
})();
```

---

## 📊 Parámetros de Query Disponibles

### Paginación
- `page[number]` - Número de página (default: 1)
- `page[size]` - Tareas por página (default: 20, max: 100)

### Filtros
- `filter[status]` - Estados: `todo`, `in_progress`, `done`, `cancelled`
- `filter[created_by]` - ID del creador o `me`
- `filter[assigned_to]` - ID del asignado, `me`, o `none`
- `filter[search]` - Buscar en título y descripción

### Ordenamiento
- `sort` - Campo para ordenar
  - Valores: `created_at`, `updated_at`, `title`, `status`
  - Prefijo `-` para descendente: `-created_at`

### Ejemplos Combinados
```bash
# Tareas pendientes asignadas a mí, ordenadas por fecha
curl "http://localhost:8000/api/v1/tasks?filter[status]=todo&filter[assigned_to]=me&sort=-created_at" \
  -H "Authorization: Bearer $TOKEN"

# Primera página de 5 tareas en progreso
curl "http://localhost:8000/api/v1/tasks?page[size]=5&filter[status]=in_progress" \
  -H "Authorization: Bearer $TOKEN"
```

---

## ⚠️ Errores Comunes

### 401 Unauthorized
```json
{"detail": "Not authenticated"}
```
**Solución**: Incluye el token en el header `Authorization: Bearer <token>`

### 403 Forbidden
```json
{"detail": "You don't have permission to perform this action"}
```
**Solución**: Tu usuario no tiene los permisos necesarios. Contacta al admin.

### 422 Validation Error
```json
{
  "detail": [
    {
      "loc": ["body", "email"],
      "msg": "value is not a valid email address",
      "type": "value_error.email"
    }
  ]
}
```
**Solución**: Verifica el formato de tus datos.

---

## 🎯 Resumen de Endpoints

| Método | Endpoint | Auth | Descripción |
|--------|----------|------|-------------|
| POST | `/auth/register` | No | Registrar usuario |
| POST | `/auth/login-json` | No | Login (JSON) ⭐ |
| POST | `/auth/login` | No | Login (Form Data) |
| GET | `/auth/me` | Sí | Usuario actual |
| GET | `/tasks` | Sí | Listar tareas |
| POST | `/tasks` | Sí | Crear tarea |
| GET | `/tasks/{id}` | Sí | Ver tarea |
| PATCH | `/tasks/{id}` | Sí | Actualizar tarea |
| DELETE | `/tasks/{id}` | Sí | Eliminar tarea |
| GET | `/users` | Admin | Listar usuarios |
| GET | `/roles` | No | Listar roles |

---

## 🔗 Documentación Interactiva

**Swagger UI**: http://localhost:8000/docs
Prueba todos los endpoints directamente desde el navegador con interfaz interactiva.

**ReDoc**: http://localhost:8000/redoc
Documentación alternativa con diseño elegante.

---

**Última actualización**: 2025-10-22
**Versión de la API**: 1.0.0
