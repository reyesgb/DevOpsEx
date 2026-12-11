# Guía de contribución

## Estrategia de ramas (Git Flow simplificado)

| Rama | Propósito | Se crea desde | Se integra a |
|---|---|---|---|
| `main` | Código estable, equivalente a producción. Cada merge dispara el despliegue. | n/a | n/a |
| `develop` | Integración continua del trabajo. Cada push dispara el pipeline. | `main` | `main` (vía PR) |
| `feature/<descripcion>` | Nueva funcionalidad | `develop` | `develop` (vía PR) |
| `hotfix/<descripcion>` | Corrección urgente en producción | `main` | `main` y `develop` (vía PR) |

## Convención de commits (Conventional Commits)

`<tipo>(<alcance>): <descripción>` más un cuerpo que explique el qué y el porqué.

Tipos: `feat`, `fix`, `docs`, `chore`, `ci`, `test`, `refactor`.

## Reglas de Pull Request
- Nunca se hace push directo a `main` ni a `develop`.
- Todo PR requiere al menos 1 aprobación de otro integrante.
- Los checks del pipeline (build, tests, SonarQube) deben estar en verde.
- El PR describe qué cambia, por qué y cómo se probó.

## Flujo de trabajo
1. `git checkout develop && git pull`
2. `git checkout -b feature/mi-cambio`
3. Commits pequeños y descriptivos
4. Push y PR hacia `develop`
5. Revisión, aprobación y merge
6. Cuando `develop` está estable, PR hacia `main`