# Anexo A. Manifiesto Kubernetes Generado — Escenario 1 (Happy Path)

> **Referencia:** Sección 9.2.1 — *Escenario 1: portal web para un congreso académico*
> **Artefacto fuente:** [`demos/outputs/congreso-de-inteligencia-artificial-2025.yaml`](../../demos/outputs/congreso-de-inteligencia-artificial-2025.yaml)
> **Traza de la sesión:** [`demos/session_logs/escenario1_happy_path.json`](../../demos/session_logs/escenario1_happy_path.json) (repetición 2)

Este anexo reproduce, sin modificaciones, el manifiesto que el `FakeK8sAdapter` escribió en disco cuando el técnico aprobó la solicitud del Escenario 1 en el panel HITL. Se obtuvo con `scripts/generate_demos.py`, que ejecuta la conversación con el agente real y aprueba la solicitud a través de la API HITL. El manifiesto contiene tres recursos de Kubernetes:

1. **`Deployment`:** la especificación del pod, con la imagen del catálogo, el puerto del contenedor y la reserva de CPU y memoria.
2. **`Service`:** expone el `Deployment` dentro del clúster y dirige el puerto 80 al `containerPort` 8080.
3. **`Ingress`:** publica el servicio en el dominio `*.apps.universidad.edu`.

El fichero se puede aplicar a un clúster con `kubectl apply -f congreso-de-inteligencia-artificial-2025.yaml`.

---

## A.1. Contexto de Generación

| Campo | Valor |
|---|---|
| **Identificador de la solicitud** | `833f2831` |
| **Herramienta MCP invocada** | `deploy_congress_web` |
| **Argumentos elegidos por el modelo** | `project_name="Congreso de Inteligencia Artificial 2025"`, `expected_traffic="medium"` |
| **Modelo LLM** | `qwen2.5:7b` (Ollama 0.40.22, local), cliente MCP por *stdio* |
| **Petición del investigador** | «Hola, necesito publicar la web del congreso de Inteligencia Artificial del departamento. Esperamos unos 200 asistentes. ¿Puedes gestionarlo?» |
| **Valores fijados por la herramienta** | Imagen `docker.io/nginxinc/nginx-unprivileged:1.31-alpine`, puerto 8080, 500m de CPU y 256Mi de memoria para tráfico medio |
| **Estado final** | `DEPLOYED`, tras `POST /hitl/approve/833f2831` (HTTP 200) |
| **Fecha** | 2026-12-13 |
| **Adaptador** | `FakeK8sAdapter` (en producción, `RealK8sAdapter` con `kubernetes-client`) |
<p align="center"><i><b>Tabla 38:</b> Contexto de Generación del Manifiesto YAML (Escenario 1).</i></p>

---

## A.2. Manifiesto YAML Completo

```yaml
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: congreso-de-inteligencia-artificial-2025
  labels:
    app: congreso-de-inteligencia-artificial-2025
spec:
  replicas: 1
  selector:
    matchLabels:
      app: congreso-de-inteligencia-artificial-2025
  template:
    metadata:
      labels:
        app: congreso-de-inteligencia-artificial-2025
    spec:
      containers:
      - name: congreso-de-inteligencia-artificial-2025
        image: docker.io/nginxinc/nginx-unprivileged:1.31-alpine
        ports:
        - containerPort: 8080
        resources:
          requests:
            cpu: 500m
            memory: 256Mi
---
apiVersion: v1
kind: Service
metadata:
  name: congreso-de-inteligencia-artificial-2025-svc
spec:
  selector:
    app: congreso-de-inteligencia-artificial-2025
  ports:
  - protocol: TCP
    port: 80
    targetPort: 8080
---
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: congreso-de-inteligencia-artificial-2025-ingress
spec:
  rules:
  - host: congreso-de-inteligencia-artificial-2025.apps.universidad.edu
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: congreso-de-inteligencia-artificial-2025-svc
            port:
              number: 80
```
<p align="center"><i><b>Listado 2:</b> Manifiesto Kubernetes generado por el FakeK8sAdapter (Deployment + Service + Ingress) para el Escenario 1, tal como quedó en disco.</i></p>

---

## A.3. Relación con el Código Fuente y Límites de la Plantilla

El manifiesto lo genera el método `deploy()` del `FakeK8sAdapter` ([`app/infrastructure/fake_k8s_adapter.py`](../../app/infrastructure/fake_k8s_adapter.py)). El adaptador construye los tres recursos como estructuras de datos y los serializa con PyYAML, sin concatenar texto. Así, ningún valor de la intención puede añadir claves ni documentos al manifiesto, aunque contenga saltos de línea o separadores YAML (§5.5).

Que el nombre del servicio sea `congreso-de-inteligencia-artificial-2025` se debe a la herramienta MCP, que normaliza el nombre propuesto por el modelo al formato DNS-1123. La imagen, el puerto y los recursos no los elige el modelo: los fija la herramienta del catálogo.

La plantilla es deliberadamente mínima. Un `RealK8sAdapter` de producción (trabajo futuro, Sección 10.3.1) debería completarla con:

- **Contexto de seguridad del pod:** `runAsNonRoot`, `allowPrivilegeEscalation: false` y eliminación de capacidades. La imagen ya se ejecuta sin privilegios, pero el clúster debe exigirlo.
- **Límites de recursos (`limits`)** además de las reservas, y sondas de disponibilidad (`readinessProbe`) y de vida (`livenessProbe`).
- **TLS en el `Ingress`** con el emisor de certificados institucional (`cert-manager`), el espacio de nombres del proyecto y etiquetas de trazabilidad (identificador de la solicitud y técnico que la aprobó).

En producción, el adaptador sustituiría la escritura en disco por una llamada autenticada a la API de Kubernetes:

```python
# Futura implementación RealK8sAdapter (pseudocódigo)
from kubernetes import client, config

config.load_incluster_config()
apps_v1 = client.AppsV1Api()
apps_v1.create_namespaced_deployment(
    namespace="sic-research",
    body=deployment_manifest,
)
```

La arquitectura hexagonal garantiza que este cambio de adaptador no requiere modificar la lógica de negocio (Sección 5.3.2), conforme al Principio de Inversión de Dependencias (DIP).
