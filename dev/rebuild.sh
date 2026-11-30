#!/bin/bash
# Copia o codigo da pasta do Windows (/repo) para o bench e reconstroi.
# Uso (de fora do container):  docker compose exec frappe bash /workspace/rebuild.sh
set -e
B=/home/frappe/frappe-bench
T=$B/apps/crm
# Espelha o repositorio: apaga antes o que existe no bench e nao existe mais em /repo
# (o bench nasce do Frappe CRM original, que tem arquivos que este fork nao tem;
# se sobrarem, o build do frontend quebra). Ficam so os arquivos gerados pelo build.
find "$T/crm" -type f ! -path "$T/crm/public/frontend/*" ! -path "$T/crm/www/crm.html" ! -name '*.pyc' -delete
rm -rf "$T/frontend/src" "$T/frontend/public" "$T/frontend/tests"
# tar -m: arquivos ficam com a data de agora (assim o build/traducao enxergam a mudanca)
tar -C /repo \
  --exclude=crm/public/frontend --exclude=crm/www/crm.html --exclude='__pycache__' \
  -cf - crm frontend/src frontend/public frontend/tests \
  | tar -C "$T" -xmf -
for f in /repo/frontend/*.js /repo/frontend/*.json /repo/frontend/*.html /repo/frontend/*.ts /repo/frontend/yarn.lock; do
  [ -f "$f" ] && cp "$f" "$T/frontend/" || true
done
# dependencias do frontend na versao que este fork pede (ex.: frappe-ui)
(cd "$T/frontend" && yarn install --silent)
if [ "$1" = "--copy-only" ]; then echo "COPY_OK"; exit 0; fi
cd $B
bench --site crm.localhost migrate
bench build --app crm
bench --site crm.localhost clear-cache
bench --site crm.localhost clear-website-cache
# o servidor de desenvolvimento guarda a lista de paginas na memoria; sem recarregar, /crm da 404
touch "$T/crm/hooks.py"
# pedidos feitos durante a copia guardam no cache uma lista de modulos incompleta ("Modulo FCRM nao
# encontrado"); limpa de novo depois que o servidor recarregou
sleep 8
bench --site crm.localhost clear-cache
echo "REBUILD_OK"
