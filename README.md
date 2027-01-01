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

## Environment setup

You need four things installed: Python 3.10+, Docker, kubectl, and a local Kubernetes cluster. Airflow is optional for local runs.

### 1. Python

```bash
python3 --version   # 3.10 or newer
make install        # installs the package plus pytest and ruff
make test           # sanity check, should pass before anything else
```

### 2. Docker

Install Docker Desktop (Mac/Windows) or Docker Engine (Linux), then check it is running:

```bash
docker --version
docker ps           # should list containers, possibly none, without errors
make docker-build   # builds database-connector-image
docker images | grep database-connector
```

### 3. Local Kubernetes

Easiest options, pick one:

```bash
# kind: cluster inside Docker, fast to start and delete
brew install kind kubectl        # or your package manager
kind create cluster --name snowflake-loader
kubectl cluster-info

# minikube: VM based, heavier, good dashboard
brew install minikube kubectl
minikube start
kubectl cluster-info
```

Load the image into the cluster, local clusters cannot pull from your Docker daemon by default:

```bash
kind load docker-image database-connector-image:latest --name snowflake-loader
# or with minikube:
minikube image load database-connector-image:latest
```

### 4. Credentials

Copy the secret template, fill in real Snowflake values, apply it. Never commit the filled file.

```bash
cp k8s/secret.example.yaml k8s/secret.yaml   # edit values, gitignored
kubectl apply -f k8s/secret.yaml
kubectl get secret snowflake-credentials
```

### 5. Run it

```bash
kubectl apply -f k8s/cronjob.yaml
kubectl get cronjobs                 # schedule and last run
kubectl create job --from=cronjob/snowflake-loader snowflake-loader-manual
kubectl get pods                     # watch the pod run and complete
kubectl logs job/snowflake-loader-manual
```

The manual job is the fastest way to test without waiting for the schedule.

### 6. Airflow (optional)

```bash
pip install "apache-airflow==2.9.*"
export AIRFLOW_HOME=~/airflow
airflow standalone                   # UI at http://localhost:8080
cp dags/snowflake_load_dag.py $AIRFLOW_HOME/dags/
```

Enable the `snowflake_load` DAG in the UI and trigger it manually for a first run.

### Keeping it running

- The CronJob lives in the cluster, so the cluster has to stay up. On a laptop that means Docker Desktop or minikube running. For real use this belongs on a managed cluster (EKS, GKE, AKS) where nodes do not sleep when you close the lid.
- Check health: `kubectl get cronjobs,pods` and `kubectl describe cronjob snowflake-loader`.
- Clean up when done: `kind delete cluster --name snowflake-loader` or `minikube stop`.

### Troubleshooting

- `ImagePullBackOff`: the image is not in the cluster. Re-run the kind/minikube image load step.
- Pod completes but nothing in Snowflake: check `kubectl logs` for the job, usually wrong account identifier format. Snowflake account looks like `xy12345.us-east-1` or your org-account name.
- Secret not found: apply the secret before the cronjob, same namespace.
