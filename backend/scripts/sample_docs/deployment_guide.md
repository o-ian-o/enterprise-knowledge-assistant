# Acme Corporation — Software Deployment Guide

**Document ID:** ENG-DEPLOY-2025-001  
**Version:** 2.1  
**Classification:** Internal — Engineering  
**Effective Date:** January 1, 2025  
**Last Reviewed:** December 1, 2024  
**Approved By:** VP of Engineering

---

## Table of Contents

1. Introduction
2. Environment Overview
3. CI/CD Pipeline Architecture
4. Pre-Deployment Checklist
5. Deployment Procedures
6. Database Migration Guidelines
7. Rollback Procedures
8. Monitoring and Alerting
9. Post-Deployment Verification
10. Troubleshooting Common Issues
11. Emergency Hotfix Process
12. Appendix: Useful Commands

---

## 1. Introduction

### 1.1 Purpose

This guide provides standardized procedures for deploying software at Acme Corporation. Following these procedures ensures reliable, repeatable, and safe deployments across all environments.

### 1.2 Audience

This document is intended for:

- Software engineers responsible for deploying code
- DevOps / Platform engineers maintaining the CI/CD pipeline
- Engineering managers overseeing release cycles
- QA engineers verifying deployments

### 1.3 Deployment Philosophy

Acme Corporation follows these deployment principles:

1. **Automate everything** — Manual steps introduce human error. Automate the pipeline end-to-end.
2. **Deploy small, deploy often** — Smaller deployments are easier to verify and faster to roll back.
3. **Feature flags over branches** — Use feature flags to decouple deployment from release.
4. **Immutable artifacts** — The same artifact that passes CI is deployed to every environment.
5. **Zero-downtime deployments** — Users should never experience downtime during a deployment.

---

## 2. Environment Overview

Acme Corporation maintains four environments:

### 2.1 Environment Details

| Environment  | Purpose                     | URL                               | Auto-deploy? | Data        |
|--------------|-----------------------------|-----------------------------------|--------------|-------------|
| **Development** | Engineer testing and integration | dev.internal.acmecorp.example.com | Yes (on push to `main`) | Synthetic |
| **Staging**  | Pre-production validation   | staging.internal.acmecorp.example.com | Yes (on tag `rc-*`) | Anonymized production copy |
| **Production** | Live customer-facing environment | app.acmecorp.example.com       | Manual (approval required) | Real |
| **Disaster Recovery** | Standby for failover | dr.internal.acmecorp.example.com | Synced from production | Replicated |

### 2.2 Infrastructure

All environments run on Kubernetes (EKS) with the following supporting services:

- **Container Registry:** Amazon ECR
- **Database:** Amazon RDS (PostgreSQL 16)
- **Cache:** Amazon ElastiCache (Redis 7)
- **Object Storage:** Amazon S3
- **CDN:** CloudFront
- **Secrets Management:** AWS Secrets Manager
- **Monitoring:** Datadog + PagerDuty
- **Logging:** Elasticsearch + Kibana (ELK Stack)

### 2.3 Access Requirements

| Environment    | Who Can Deploy                     | Approval Required?             |
|----------------|-------------------------------------|--------------------------------|
| Development    | Any engineer                        | No                             |
| Staging        | Any engineer                        | No (automatic on RC tag)       |
| Production     | On-call engineer + release manager  | Yes (2 approvers in GitHub PR) |
| Disaster Recovery | Platform engineering team only   | Yes (CISO + VP Eng)            |

---

## 3. CI/CD Pipeline Architecture

### 3.1 Pipeline Stages

The CI/CD pipeline is implemented in GitHub Actions and consists of the following stages:

```
┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌──────────┐
│  Commit   │───▶│   Build  │───▶│   Test   │───▶│  Deploy  │───▶│  Verify  │
│  & Lint   │    │ & Package│    │  Suite   │    │ to Env   │    │  & Gate  │
└──────────┘    └──────────┘    └──────────┘    └──────────┘    └──────────┘
```

### 3.2 Stage Details

**Stage 1: Commit & Lint**
- Triggered on every push and pull request
- Runs linting (Ruff for Python, ESLint for JavaScript)
- Checks code formatting (Black for Python, Prettier for JS)
- Validates commit message format (Conventional Commits)
- Duration: ~1 minute

**Stage 2: Build & Package**
- Builds the Docker image using a multi-stage Dockerfile
- Tags the image with the Git SHA and branch name
- Pushes the image to the container registry
- Generates a Software Bill of Materials (SBOM)
- Duration: ~3 minutes

**Stage 3: Test Suite**
- Runs unit tests (pytest for backend, Vitest for frontend)
- Runs integration tests against a test database
- Runs security scans (Trivy for container, Bandit for Python)
- Computes and reports code coverage (minimum threshold: 80%)
- Duration: ~5 minutes

**Stage 4: Deploy to Environment**
- Updates the Kubernetes manifests with the new image tag
- Applies the manifests using `kubectl apply` or Helm upgrade
- Waits for rollout to complete
- Duration: ~3 minutes

**Stage 5: Verify & Gate**
- Runs smoke tests against the deployed environment
- Checks health endpoints
- Validates key user flows with end-to-end tests (Playwright)
- On failure, automatically triggers rollback
- Duration: ~5 minutes

### 3.3 Pipeline Configuration

The pipeline is defined in `.github/workflows/deploy.yml`. Key environment variables are sourced from GitHub repository secrets and environment-specific variable groups.

### 3.4 Artifact Versioning

- All artifacts use semantic versioning: `MAJOR.MINOR.PATCH`
- Development builds append the Git SHA: `1.2.3-abc1234`
- Release candidates use: `1.2.3-rc.1`
- Production releases use the bare version: `1.2.3`

---

## 4. Pre-Deployment Checklist

Before initiating any deployment, verify the following:

### 4.1 Code Readiness

- [ ] All CI checks pass (lint, build, tests, security scan)
- [ ] Code review approved by at least 2 reviewers
- [ ] No merge conflicts with the target branch
- [ ] Feature flags are configured for any new features
- [ ] CHANGELOG.md is updated with the new version entry

### 4.2 Database Readiness

- [ ] Migration scripts are tested in staging
- [ ] Migrations are backward-compatible (see Section 6)
- [ ] Data migration scripts (if any) have been validated against a copy of production data
- [ ] Database backup completed within the last 4 hours

### 4.3 Infrastructure Readiness

- [ ] Sufficient cluster capacity for the deployment (check node autoscaler)
- [ ] Secrets and environment variables are up to date in Secrets Manager
- [ ] TLS certificates are valid (minimum 30 days until expiration)
- [ ] CDN cache invalidation plan is in place (if static assets changed)

### 4.4 Communication

- [ ] Deployment window is scheduled and communicated to stakeholders
- [ ] On-call engineer is available and aware of the deployment
- [ ] Customer-facing changelog or release notes are prepared
- [ ] Status page is ready to be updated if downtime is expected (it shouldn't be)

---

## 5. Deployment Procedures

### 5.1 Standard Deployment (Development / Staging)

Development and staging deployments are automated:

1. **Development:** Merge to `main` triggers automatic deployment to dev.
2. **Staging:** Create a Git tag matching `rc-*` (e.g., `rc-1.2.3`) to trigger staging deployment.

```bash
# Tag a release candidate
git tag rc-1.2.3
git push origin rc-1.2.3
```

### 5.2 Production Deployment

Production deployments require explicit approval:

1. **Create a Release PR:**
   - Create a branch `release/1.2.3` from `main`
   - Update `version.py` / `package.json` with the new version
   - Update `CHANGELOG.md`
   - Open a PR targeting `production`

2. **Get Approvals:**
   - Minimum 2 code review approvals
   - QA sign-off (comment "QA-APPROVED" on the PR)
   - Release manager approval

3. **Merge the PR:**
   - Merge triggers the production deployment pipeline
   - The deployer must be available to monitor for the next 30 minutes

4. **Verify:**
   - Check the deployment dashboard in Datadog
   - Run the production smoke test suite
   - Verify key metrics (error rate, latency, throughput)

5. **Tag the Release:**
   ```bash
   git tag v1.2.3
   git push origin v1.2.3
   ```

### 5.3 Deployment Windows

| Environment | Deployment Window             | Freeze Periods              |
|-------------|-------------------------------|-----------------------------|
| Development | Anytime                       | None                        |
| Staging     | Business hours (9 AM – 5 PM)  | None                        |
| Production  | Tue – Thu, 10 AM – 2 PM ET   | Fridays, weekends, holidays |
| Emergency   | Anytime (with CISO approval)  | None                        |

---

## 6. Database Migration Guidelines

### 6.1 Migration Principles

- **Always backward-compatible:** The old code must be able to run with the new schema, and vice versa. This enables zero-downtime deployments and safe rollbacks.
- **No destructive changes in one step:** Column renames, type changes, and table drops require a multi-step migration across 2–3 releases.
- **Test with production-scale data:** Run migrations against a copy of production data before deploying.

### 6.2 Safe Migration Patterns

**Adding a column:**
```sql
-- Safe: nullable column with default
ALTER TABLE orders ADD COLUMN priority VARCHAR(20) DEFAULT 'normal';
```

**Renaming a column (3-step process):**
```
Release 1: Add new column, update code to write to both columns
Release 2: Backfill old data, update code to read from new column
Release 3: Remove old column
```

**Dropping a table (2-step process):**
```
Release 1: Remove all code references to the table
Release 2: Drop the table
```

### 6.3 Migration Commands

```bash
# Generate a new migration (Django)
python manage.py makemigrations --name descriptive_name

# Review the generated SQL
python manage.py sqlmigrate app_name 0042_descriptive_name

# Apply migrations
python manage.py migrate

# Roll back to a specific migration
python manage.py migrate app_name 0041_previous_migration
```

### 6.4 Large Data Migrations

For migrations affecting more than 1 million rows:

1. Run the migration in batches (10,000 rows per batch)
2. Use background tasks (Celery) for data backfills
3. Monitor database CPU and I/O during the migration
4. Schedule during low-traffic periods
5. Have a tested rollback script ready

---

## 7. Rollback Procedures

### 7.1 When to Roll Back

Initiate a rollback when:

- Error rate exceeds 1% for more than 5 minutes after deployment
- P50 latency increases by more than 50%
- Critical functionality is broken (login, checkout, data processing)
- Security vulnerability is discovered in the new release

### 7.2 Automated Rollback

The CI/CD pipeline includes automatic rollback:

- Post-deployment smoke tests run for 5 minutes
- If any smoke test fails, the pipeline automatically rolls back to the previous version
- An alert is sent to the deployer and the on-call channel

### 7.3 Manual Rollback

If automatic rollback fails or the issue is discovered after the verification window:

```bash
# Option 1: Roll back Kubernetes deployment
kubectl rollout undo deployment/backend -n production
kubectl rollout undo deployment/frontend -n production

# Option 2: Deploy a specific previous version via Helm
helm rollback acme-app 42 -n production

# Option 3: Re-deploy a specific image tag
kubectl set image deployment/backend \
  backend=123456789.dkr.ecr.us-east-1.amazonaws.com/backend:v1.2.2 \
  -n production
```

### 7.4 Database Rollback

If database migrations need to be rolled back:

```bash
# Identify the previous migration
python manage.py showmigrations app_name

# Roll back to the previous migration
python manage.py migrate app_name 0041_previous_migration
```

**Important:** Only backward-compatible migrations can be safely rolled back. If a migration drops data, the data must be restored from backup.

### 7.5 Post-Rollback Actions

1. Notify the team via the #deployments Slack channel
2. Update the incident tracker
3. Investigate root cause before attempting re-deployment
4. Write a post-mortem if the issue affected customers

---

## 8. Monitoring and Alerting

### 8.1 Key Metrics to Monitor

| Metric                     | Warning Threshold | Critical Threshold | Dashboard             |
|----------------------------|-------------------|--------------------|------------------------|
| HTTP Error Rate (5xx)      | > 0.5%            | > 1%               | Datadog → API Health   |
| P50 Response Latency       | > 200ms           | > 500ms            | Datadog → API Latency  |
| P99 Response Latency       | > 1s              | > 3s               | Datadog → API Latency  |
| CPU Utilization            | > 70%             | > 90%              | Datadog → Infrastructure |
| Memory Utilization         | > 75%             | > 90%              | Datadog → Infrastructure |
| Database Connection Pool   | > 80% used        | > 95% used         | Datadog → Database     |
| Queue Depth (Celery)       | > 1,000 tasks     | > 5,000 tasks      | Datadog → Workers      |
| Disk Usage                 | > 80%             | > 90%              | Datadog → Infrastructure |

### 8.2 Alerting Channels

| Severity    | Notification Method                     | Response Expectation         |
|-------------|----------------------------------------|------------------------------|
| Critical    | PagerDuty (phone call + SMS)           | Acknowledge within 5 min     |
| High        | PagerDuty (push notification)          | Acknowledge within 15 min    |
| Warning     | Slack #alerts channel                   | Review within 1 hour         |
| Info        | Datadog dashboard (no notification)    | Review during business hours |

### 8.3 Health Check Endpoints

Every service must expose the following endpoints:

```
GET /health/live     → 200 OK (process is running)
GET /health/ready    → 200 OK (ready to accept traffic, dependencies connected)
GET /health/startup  → 200 OK (initial setup complete)
```

Kubernetes uses these for liveness, readiness, and startup probes respectively.

### 8.4 Log Aggregation

- Application logs are shipped to Elasticsearch via Filebeat
- Log format: structured JSON with timestamp, level, service, trace_id, message
- Log retention: 30 days in hot storage, 12 months in cold storage (S3)
- Use trace IDs to correlate logs across services for a single request

---

## 9. Post-Deployment Verification

### 9.1 Immediate Verification (0–5 minutes)

1. Check that all pods are in `Running` state
2. Verify health check endpoints return 200
3. Check the error rate in Datadog — should be at or below pre-deployment baseline
4. Confirm the correct version is deployed: `GET /api/version`

### 9.2 Short-Term Verification (5–30 minutes)

1. Monitor key business metrics (orders, signups, API calls)
2. Check for error spikes in application logs
3. Verify database migration was applied correctly
4. Test critical user flows manually (login, search, data retrieval)

### 9.3 Extended Verification (30 minutes – 24 hours)

1. Monitor memory usage for leaks
2. Check that background tasks (Celery) are processing normally
3. Verify that scheduled jobs (cron) run successfully
4. Review customer support channels for reported issues

---

## 10. Troubleshooting Common Issues

### 10.1 Deployment Fails to Start

**Symptom:** Pods stuck in `CrashLoopBackOff` or `ImagePullBackOff`.

**Common Causes:**
- Image tag not found in registry → Verify the image was pushed and tag is correct
- Missing environment variables → Check Secrets Manager and Kubernetes ConfigMaps
- Database connection failure → Verify DB credentials and network connectivity
- Port already in use → Check for conflicting services

**Resolution:**
```bash
# Check pod status and events
kubectl describe pod <pod-name> -n production

# Check pod logs
kubectl logs <pod-name> -n production --previous

# Check if the image exists
aws ecr describe-images --repository-name backend --image-ids imageTag=v1.2.3
```

### 10.2 Migration Fails

**Symptom:** Database migration throws an error during deployment.

**Common Causes:**
- Lock timeout on large tables → Increase lock timeout or run during low traffic
- Duplicate migration → Fake the migration if the change was already applied
- Missing dependency → Ensure migration dependencies are correct

**Resolution:**
```bash
# Check migration status
python manage.py showmigrations

# Fake a migration (if change was already applied manually)
python manage.py migrate app_name 0042 --fake

# Check for locks on PostgreSQL
SELECT * FROM pg_locks WHERE NOT granted;
```

### 10.3 High Error Rate After Deployment

**Symptom:** 5xx error rate spikes above normal levels.

**Diagnostic Steps:**
1. Check application logs for stack traces
2. Verify database connectivity and query performance
3. Check if any dependent service is down
4. Review recent changes in the deployment diff

**If unresolvable within 15 minutes:** Roll back immediately using Section 7.

### 10.4 Memory Leak

**Symptom:** Memory usage steadily increases over time, eventually causing OOM kills.

**Diagnostic Steps:**
1. Check pod restart count: `kubectl get pods -n production`
2. Review memory graphs in Datadog
3. Profile the application with `py-spy` or `memory_profiler`
4. Check for large objects held in global state or caches

### 10.5 Slow Queries

**Symptom:** Increased response latency correlated with database query times.

**Resolution:**
```sql
-- Find slow queries on PostgreSQL
SELECT pid, now() - pg_stat_activity.query_start AS duration, query, state
FROM pg_stat_activity
WHERE (now() - pg_stat_activity.query_start) > interval '5 seconds'
ORDER BY duration DESC;

-- Check for missing indexes
EXPLAIN ANALYZE <slow query>;
```

---

## 11. Emergency Hotfix Process

For critical production issues that cannot wait for the standard deployment cycle:

### 11.1 Process

1. **Branch:** Create a `hotfix/description` branch from the `production` branch
2. **Fix:** Apply the minimal fix (no feature work, no refactoring)
3. **Test:** Run the full CI suite; QA performs targeted testing
4. **Review:** Minimum 1 code review approval (2 preferred)
5. **Deploy:** Follow the production deployment procedure (Section 5.2)
6. **Backport:** Cherry-pick the fix to the `main` branch

### 11.2 Timeline

| Step          | Target Time     |
|---------------|-----------------|
| Fix committed  | < 1 hour        |
| CI + Review    | < 30 minutes    |
| Deployed       | < 30 minutes    |
| **Total**      | **< 2 hours**   |

### 11.3 Communication

- Post in #incidents with severity, impact, and ETA
- Update the status page if customer-facing
- Notify the on-call manager
- Schedule a post-mortem within 48 hours

---

## 12. Appendix: Useful Commands

### 12.1 Kubernetes

```bash
# View all pods in production
kubectl get pods -n production

# View pod logs (last 100 lines)
kubectl logs <pod-name> -n production --tail=100

# Exec into a running container
kubectl exec -it <pod-name> -n production -- /bin/bash

# View deployment history
kubectl rollout history deployment/backend -n production

# Scale a deployment
kubectl scale deployment/backend --replicas=5 -n production

# Port-forward for debugging
kubectl port-forward svc/backend 8000:8000 -n production
```

### 12.2 Docker (Local)

```bash
# Build and start all services
docker-compose up --build

# View running containers
docker-compose ps

# View logs for a specific service
docker-compose logs -f backend

# Run a management command
docker-compose exec backend python manage.py <command>

# Access the database
docker-compose exec db psql -U postgres -d enterprise_kb
```

### 12.3 Django

```bash
# Create new migrations
python manage.py makemigrations

# Apply migrations
python manage.py migrate

# Create a superuser
python manage.py createsuperuser

# Open a Django shell
python manage.py shell

# Run tests
python manage.py test --verbosity=2

# Collect static files
python manage.py collectstatic --noinput
```

---

*This guide is maintained by the Platform Engineering team. For questions or updates, contact platform@acmecorp.example.com or post in the #platform-engineering Slack channel.*
