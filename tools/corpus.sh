#!/usr/bin/env bash
# Referências públicas. Não executa código baixado.
set -u
mkdir -p repositories/ref
for r in "$@"; do
 n=${r#*/}
 if [ ! -d "repositories/ref/$n" ];then
 (git clone --depth=1 --quiet "https://github.com/$r.git" "repositories/ref/$n" && git -C "repositories/ref/$n" log -1 --pretty="%H $r") >>logs/A-ref.log 2>&1 &
 fi
 if [ "$(jobs -pr|wc -l)" -ge 4 ];then wait -n;fi
done
wait
