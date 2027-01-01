# k8s-airflow-snowflake

A small scheduled loader: Airflow triggers the job, Kubernetes runs it as a CronJob, Python inserts into Snowflake. I built this to learn how the three pieces fit together, and to have a template I can reuse when a pipeline needs to run on a cluster instead of a laptop.

## Architecture

```mermaid
flowchart LR
    A[Airflow DAG<br/>snowflake_load, daily] -->|triggers| B[Kubernetes CronJob<br/>snowflake-loader]
    B --> C[Container<br/>python -m snowflake_loader.loader]
    C -->|reads credentials| D[K8s Secret<br/>snowflake-credentials]
    C -->|INSERT| E[(Snowflake<br/>SAMPLE_DATA)]
```

## How a run flows

```mermaid
sequenceDiagram
    participant Airflow
    participant K8s as Kubernetes
    participant Loader as snowflake_loader
    participant SF as Snowflake
    Airflow->>K8s: schedule fires (daily)
    K8s->>Loader: start container, inject Secret as env vars
    Loader->>SF: connect (warehouse COMPUTE_WH)
    Loader->>SF: INSERT INTO SAMPLE_DATA
    SF-->>Loader: commit ok
    Loader-->>K8s: exit 0, pod completes
```

## Structure

```
src/snowflake_loader/
    config.py    SnowflakeConfig, reads credentials from env
    loader.py    connect, insert, main
dags/
    snowflake_load_dag.py   Airflow DAG, daily schedule
k8s/
    cronjob.yaml            runs the loader on a schedule
    secret.example.yaml     credential template, copy and fill in
tests/
    test_config.py
Dockerfile
pyproject.toml
Makefile
```

## Design choices

- CronJob, not Deployment. The first version used a Deployment, which is wrong for a batch insert: a Deployment keeps a pod alive forever. A CronJob runs, finishes, and goes away.
- Credentials come from a Kubernetes Secret, injected as environment variables. Nothing sensitive in the image or in git.
- The loader is a plain Python package with a main guard, so Airflow, Kubernetes and a local terminal all run the exact same code path.
- Config is a frozen dataclass built from env vars. Missing variables fail fast with a clear error instead of a confusing Snowflake auth failure.

## How to run

Local:

```bash
make install
export SNOWFLAKE_USER=... SNOWFLAKE_PASSWORD=... SNOWFLAKE_ACCOUNT=...
export SNOWFLAKE_DATABASE=... SNOWFLAKE_SCHEMA=...
python -m snowflake_loader.loader
make test
```

On Kubernetes:

```bash
make docker-build
# edit k8s/secret.example.yaml with real values first, do not commit them
make k8s-apply
kubectl get cronjobs
```

Airflow: drop `dags/snowflake_load_dag.py` into your Airflow dags folder. The task runs the same loader module.
