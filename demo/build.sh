#!/usr/bin/env sh
# Builds the two demo JARs: the legacy Java 8 library (v1) and its "AI-upgraded" Java 21 version (v2).
set -eu
cd "$(dirname "$0")"
build() {
  rm -rf build && mkdir -p build
  javac --release "$2" -g:none -nowarn -d build $(find "$1" -name '*.java')
  jar --create --file "../migrateproof/examples/$3" --date=2026-01-01T00:00:00Z -C build .
  rm -rf build
  echo "Built migrateproof/examples/$3 (Java $2 bytecode)"
}
build v1-src 8 legacy-bank-v1.jar
build v2-src 21 legacy-bank-v2.jar
