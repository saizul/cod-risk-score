# Changelog

All notable changes to this project are documented here. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses [Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.0] - 2026-12-07

### Added

- Bangladesh mobile number validation and normalisation with operator detection (Grameenphone, Robi, Airtel, Banglalink, Teletalk) and fake-pattern checks
- Customer history from a past orders CSV: delivered, returned and cancelled counts, return rate and average order value
- Address quality checks against 64 districts plus thanas and Dhaka/Chattogram areas in English and Bangla
- Order value vs customer average and a high-value threshold for new customers
- Duplicate orders from the same phone within a time window
- Blocklist for phones, names and address keywords
- Explainable 0-100 score with reasons, levels and a suggested action
- CLI: `score` (CSV in, CSV/JSON/text out), `check` for one order, `phone` for one number; formula-injection-safe CSV
