#!/usr/bin/env bash
# Vérifie le film en local, sans compilation ni rendu.
cd "$(dirname "$0")/../bloodshot" && cp ../films/*.blood src/examples/flagship/
TC=$PWD/.toolchain/blood-0.0.29-e81cbcb1b
BLOOD_STD_STORE=$TC/bin/std-store BLOOD_CACHE_DIR=$(realpath ../.cache-blood) timeout 110 nice "$TC/bin/blood" check . 2>&1
