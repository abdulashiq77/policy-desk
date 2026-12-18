# ADR 8: Shared database with tenant filtering, not one database per customer
Status: accepted

## Context
PolicyDesk serves multiple organisations (such as Acme and Globex) on one server with a small team and a laptop-friendly setup.

## Options
One database per customer; one shared database with `tenant_id` filtering in every query (and Row Level Security in PostgreSQL later).

## Decision
One shared database with `tenant_id` on every business table, enforced in `app/repo.py` and backed by `db/postgres/schema_rls.sql` when moving to PostgreSQL.

## Consequences
One schema to migrate, back up, and monitor, with no per-tenant connection pools or provisioning delays. Stronger physical isolation and single-tenant restore/erasure are traded away, so a bug in a query could leak across tenants unless caught by repository rules, cross-tenant tests, and PostgreSQL RLS.

## Revisit when
A customer contract requires physical isolation or a dedicated data region, per-customer backup/restore SLAs differ, or one noisy tenant degrades others.
