# DevOpsEx: ciclo de vida DevOps de una aplicación de microservicios

Evaluación Final Transversal, **DOY0101 Ingeniería DevOps** (Duoc UC).

**Integrantes:** `Pablo reyes, Matias Vargas`

El código base de los microservicios proviene del repositorio de la asignatura
([GabrielGrobier/deploy-microservice-eks-kiali](https://github.com/GabrielGrobier/deploy-microservice-eks-kiali)).
El trabajo de este repositorio es la automatización de su ciclo de vida: control de versiones,
contenedores, CI/CD, análisis de calidad y seguridad, despliegue en Kubernetes y observabilidad.

---

## 1. Arquitectura

| Servicio | Puerto | Rutas | Función |
|---|---|---|---|
| `backend1` | 5001 | `/posts`, `/health` | Obtiene posts desde JSONPlaceholder |
| `backend2` | 5002 | `/users`, `/health` | Obtiene usuarios desde JSONPlaceholder |
| `frontend` | 5000 | `/`, `/show_posts`, `/show_users`, `/health` | Interfaz web que consume ambos backends |

Todos están hechos en Python (Flask) y se ejecutan con gunicorn. El frontend encuentra a los
backends por su nombre DNS (`backend1-service`, `backend2-service`), igual en Docker Compose
que en Kubernetes.

```
Navegador ──> frontend ──> backend1 ──> JSONPlaceholder (/posts)
                      └──> backend2 ──> JSONPlaceholder (/users)
```

### Ejecutar en local

```bash
docker compose up --build -d     # levanta los tres servicios
docker compose ps                # deben quedar "healthy"
# abrir http://localhost:5000
docker compose down
```

Ejecutar las pruebas de un servicio dentro de su contenedor:

```bash
docker build --target test ./backend1
```

---

## 2. Estrategia de ramas (IE1, IE2)

### Modelos considerados

| Modelo | Cómo funciona | Aplicabilidad en equipos en la nube |
|---|---|---|
| **GitHub Flow** | Solo `main` más ramas cortas y PR | Muy simple. Sirve cuando cada merge a `main` se despliega de inmediato |
| **Trunk-based** | Todos integran a `main` varias veces al día | Exige feature flags y una CI muy madura |
| **Git Flow** | `main`, `develop`, `feature/*`, `release/*`, `hotfix/*` | Separa lo estable de lo que se integra, útil con varios entornos |

### Modelo elegido: Git Flow simplificado

| Rama | Propósito | Se crea desde | Se integra a |
|---|---|---|---|
| `main` | Código estable, equivale a producción. Cada push dispara el despliegue | n/a | n/a |
| `develop` | Integración. Cada push dispara el pipeline de CI y publica imágenes | `main` | `main` (PR) |
| `feature/*` | Nueva funcionalidad | `develop` | `develop` (PR) |
| `hotfix/*` | Corrección urgente en producción | `main` | `main` y `develop` (PR) |
| `fix/*` | Corrección no urgente | `develop` | `develop` (PR) |

**Justificación:** la pauta exige que el pipeline se dispare en push a `develop` y en PR hacia `main`,
lo que supone una rama de integración, y GitHub Flow no la tiene. Trunk-based exige una madurez de CI
y feature flags que no se justifica para un equipo de dos personas. Se omitió `release/*` porque
solo hay un entorno de producción simulado y no aportaba valor.

La convención de commits, las reglas de PR y el flujo detallado están en [`CONTRIBUTING.md`](CONTRIBUTING.md).

**Nota:** el commit inicial se subió directo a `main`, porque no se puede abrir un PR sobre un
repositorio vacío. Todo cambio posterior pasó por pull request.

---

## 3. Pipelines (IE4, IE6, IE7, IE8, IE9)

| Workflow | Archivo | Se dispara en | Qué hace |
|---|---|---|---|
| **CI** | `.github/workflows/ci.yml` | Push a `develop`; PR a `develop` y `main` | Construye el stage `test` de cada Dockerfile (ejecuta pytest dentro del contenedor) para los 3 servicios en paralelo. Solo si **todas** pasan (`needs`), y solo en push, publica las imágenes en Docker Hub |
| **SonarCloud** | `.github/workflows/sonarcloud.yml` | PR a `develop` y `main`; push a `main` | Análisis estático. Con `sonar.qualitygate.wait=true` el job falla si no se cumple el quality gate, lo que interrumpe el flujo |
| **CD** | `.github/workflows/deploy.yml` | PR a `main`; push a `main` | En PR: pruebas de aceptación en un clúster Kubernetes temporal (kind). En push a `main`: despliegue a producción simulada, solo si las de aceptación pasaron, y con aprobación manual |
| **Dependabot** | `.github/dependabot.yml` | Semanal | Revisa dependencias pip, imágenes base Docker y versiones de Actions |

### Contenedores (IE6)

- Dockerfile **multi-stage** (`base`, `test`, `production`). La imagen final no incluye las herramientas de prueba.
- Imagen `python:3.12-slim`, dependencias con versiones fijas (`requirements.txt`).
- Corre como **usuario no root** (uid 10001), con `HEALTHCHECK` sobre `/health`.
- Gunicorn en lugar del servidor de desarrollo de Flask, con logs de acceso y error a stdout.
- Imágenes publicadas: `psreyes777/backend1-service`, `psreyes777/backend2-service`, `psreyes777/frontend-service`,
  etiquetadas con `latest` y con el SHA del commit para trazabilidad.

### Pruebas automatizadas (IE7)

Cada servicio tiene pruebas con pytest que simulan (mocks) la API externa, por lo que no dependen de internet.
Cubren `/health`, el caso exitoso y el caso de falla de la API. Las del frontend simulan además los dos backends.

### Seguridad y calidad (IE8)

- **SonarCloud**: análisis estático con quality gate que bloquea el PR. Detectó que referenciar una acción de terceros
  por etiqueta es un riesgo de cadena de suministro; se corrigió fijándola por SHA de commit completo.
- **Dependabot**: análisis de dependencias, alertas y actualizaciones de seguridad.
- **Secret scanning y push protection** activados en el repositorio.
- Secretos (`DOCKERHUB_USERNAME`, `DOCKERHUB_TOKEN`, `SONAR_TOKEN`) guardados como GitHub Secrets.
- Contenedores sin root, sin escalada de privilegios y con límites de recursos.

---

## 4. Despliegue en Kubernetes (IE9, IE10)

Los manifiestos están en `backend1/kubernetes`, `backend2/kubernetes` y `frontend/kubernetes`.

- **2 réplicas** por servicio, para disponibilidad.
- **Readiness y liveness probes** sobre `/health`.
- **requests y limits** de CPU y memoria.
- **HorizontalPodAutoscaler** (2 a 5 réplicas al 70% de CPU).
- `securityContext`: `runAsNonRoot`, uid 10001, sin escalada de privilegios.
- Servicio del frontend de tipo `LoadBalancer`.
- Cada despliegue registra el commit con la anotación `kubernetes.io/change-cause` (trazabilidad).

El entorno de producción es **simulado con kind** (Kubernetes dentro del runner de GitHub), sin costo.

---

## 5. Observabilidad (IE11, IE12)

Detalle en [`docs/OBSERVABILIDAD.md`](docs/OBSERVABILIDAD.md).

- **Logging:** cada servicio escribe en stdout (`docker compose logs`, `kubectl logs`).
- **Istio:** `istios-files/kubernetes/istio-traffic.yaml` define Gateway, VirtualService con timeout y reintentos,
  DestinationRule por backend con balanceo `LEAST_REQUEST` y detección de outliers, y mTLS estricto.
- **Kiali:** `istios-files/kubernetes/kiali-service.yaml` expone el panel que visualiza las métricas que genera Istio.

---

## 6. Gobernanza y cumplimiento (IE13)

- **Ruleset** sobre `main` y `develop`: sin borrado, sin force push y con pull request obligatorio.
- **Environment `production`** con revisores requeridos: ningún despliegue a producción sale sin aprobación.
- **Controles automáticos previos al despliegue:** pruebas unitarias, quality gate de SonarCloud y pruebas de aceptación en Kubernetes.

---

## 7. Evidencia

| Qué | Dónde |
|---|---|
| Ejecuciones de los pipelines | [Actions](https://github.com/reyesgb/DevOpsEx/actions) |
| Pull requests (feature, hotfix a `main` y a `develop`, releases) | [PR cerrados](https://github.com/reyesgb/DevOpsEx/pulls?q=is%3Apr+is%3Aclosed) |
| Hotfix `hotfix/imagenes-dockerhub-propio` y tag `v1.0.1` | [Tags](https://github.com/reyesgb/DevOpsEx/tags) |
| Imágenes publicadas | [backend1](https://hub.docker.com/r/psreyes777/backend1-service) · [backend2](https://hub.docker.com/r/psreyes777/backend2-service) · [frontend](https://hub.docker.com/r/psreyes777/frontend-service) |
| Análisis de calidad | [SonarCloud](https://sonarcloud.io/project/overview?id=reyesgb_DevOpsEx) |
| Alertas de dependencias y secretos | [Security](https://github.com/reyesgb/DevOpsEx/security) |
| Historial de commits con trazabilidad | [Commits](https://github.com/reyesgb/DevOpsEx/commits/main) |

### Hotfix de ejemplo (IE3)

Los `deployment.yaml` apuntaban a las imágenes del repositorio original, por lo que un despliegue desde `main`
habría ejecutado código ajeno. Se corrigió en `hotfix/imagenes-dockerhub-propio`, con un PR hacia `main`, otro hacia
`develop` (para que el arreglo no se pierda en la próxima integración) y el tag `v1.0.1`.

---

## 8. Limitaciones y trabajo pendiente

Esto no está implementado o funciona con restricciones:

- **AWS CloudWatch:** no se implementó, porque no hay cuenta de AWS disponible. Las métricas y logs se
  cubren con Istio/Kiali, `kubectl logs` y los paneles de GitHub Actions y SonarCloud.
- **Snyk:** no se integró. El análisis de dependencias se cubre con Dependabot y SonarCloud.
- **Istio:** los manifiestos están definidos, pero el pipeline no los despliega, porque el clúster temporal
  (kind) no tiene Istio instalado.
- **HPA:** el recurso se crea, pero kind no trae `metrics-server`, así que no escala en el entorno simulado.
- **Dashboards personalizados:** no hay dashboards propios. Se usan los paneles de las herramientas mencionadas.

---

## 9. Declaración de uso de Inteligencia Artificial

Se utilizó **Claude (Anthropic)** como asistente de apoyo durante el desarrollo. Su uso fue:

- Generar borradores de Dockerfiles, `docker-compose.yml`, workflows de GitHub Actions, manifiestos de
  Kubernetes e Istio, y de los documentos `CONTRIBUTING.md`, `docs/OBSERVABILIDAD.md` y este README.
- Orientar en la depuración de errores del pipeline (por ejemplo `.dockerignore`, hashes de acciones, configuración de SonarCloud).

Todo el contenido generado fue ejecutado, probado y validado por el equipo en sus propios computadores y en
GitHub Actions, y los errores encontrados se corrigieron en commits propios.

`[Completar: qué partes escribió y decidió el equipo por su cuenta]`

---

## 10. Conclusiones y reflexiones individuales

Con este proyecto aprendimos a (automatizar pruebas en un pipeline / usar ramas y pull
requests sin perder trabajo / contenerizar una aplicación con Docker / desplegar en
Kubernetes). Lo que más nos costó fue el .dockerignore, el
análisis automático de SonarCloud, el PR abierto contra main.