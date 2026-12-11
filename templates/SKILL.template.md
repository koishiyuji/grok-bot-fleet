---
name: <layer>-<what>-<object>
description: >-
  Use when <trigger, including trigger phrases>. <What it does and returns>.
  Not for <look-alike case> -> <other skill>.
metadata:
  display-name: "<human-readable name>"
  version: "1.0.0"
  status: "draft"            # draft | active | retired
  owner: "<owning bot or role>"
  approver: "owner"
  layer: "<core|dev|ops|mkt|biz>"
  review-by: "<YYYY-MM-DD>"
  protected: "false"
---
# <Name>

**Goal:** <one line: what counts as done>

## When to use / not use
- Use: <trigger 1>, <trigger 2>
- Not: <look-alike> -> `<other skill>`

## Needs (inputs, permissions, logins)
- <input> (from <where>); <connection or login required>

## Steps
1. <step>
2. <step>

## Checks (evidence that it worked)
- <command or file that proves it>

## Rollback
- <how to undo; usually `git revert <commit>`>
