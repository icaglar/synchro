---
id: shared-anti-storing-jwt-in-localstorage
type: anti-pattern
title: Storing JWT in LocalStorage
status: validated
tags: [auth]
created_at: 2026-05-09
updated_at: 2026-05-09
project: shared
source:
  type: manual
  evidence: []
schema_version: "1.0"
related: []
---

## What
Storing JWT in LocalStorage.

## Why bad
XSS risk.

## Use instead
HttpOnly cookies.
