# Monitoreo y logging

## Logging
- Cada servicio corre con gunicorn y escribe los logs de acceso y de error en stdout.
- Ver logs en Docker Compose: `docker compose logs -f`
- Ver logs en Kubernetes: `kubectl logs deployment/backend1-deployment`
- Los probes readiness y liveness (`/health`) y el HEALTHCHECK de Docker detectan servicios caidos.

## Monitoreo con Istio y Kiali
- Con la inyeccion de sidecars (`istio-injection=enabled`), Istio genera metricas de trafico de cada servicio sin cambiar el codigo: peticiones por segundo, latencia y tasa de errores.
- Prometheus recolecta esas metricas y Kiali las muestra como grafo de servicios.
- Configuracion en `istios-files/kubernetes/istio-traffic.yaml`:
  - Gateway y VirtualService: entrada de trafico al frontend, con timeout y reintentos.
  - DestinationRule: balanceo LEAST_REQUEST y deteccion de outliers (expulsa pods que fallan 3 veces seguidas con 5xx).
  - PeerAuthentication: mTLS estricto entre servicios.

## Metricas del pipeline
- Resultado de pruebas, analisis y quality gate: pestana Actions y panel de SonarCloud.
- Versiones desplegadas: anotacion `kubernetes.io/change-cause` en cada Deployment.

## AWS CloudWatch
Pendiente: no se ha desplegado, no hay cuenta de AWS configurada.
