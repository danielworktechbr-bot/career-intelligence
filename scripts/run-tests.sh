#!/bin/sh
cd "$(dirname "$0")/../apps/api" && python -m pytest tests -q
