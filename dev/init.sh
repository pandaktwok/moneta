#!/bin/bash
# Prepara e liga o PandaProject de teste.
#
# O bench fica dentro do container e e remontado quando o container e recriado.
# O que nao pode se perder fica fora dele:
#   - o banco, no volume do MariaDB (mariadb-data);
#   - a pasta do site (senha do banco, chave das senhas guardadas e anexos), no volume site-data.
# Este script nunca apaga um banco: se existir banco sem a pasta do site, ele para e avisa.
set -e

CASA=/home/frappe
B=$CASA/frappe-bench
SITE=crm.localhost
DADOS=$CASA/site-data
GUARDADO=$DADOS/$SITE
PRONTO=$B/.panda-pronto

# Container ja montado (parou e voltou): so liga.
if [ -f "$PRONTO" ]; then
    cd "$B"
    exec bench start
fi

if [ -d "$B" ]; then
    # Site criado por uma versao antiga deste script, ainda dentro do container: nao mexe.
    if [ -d "$B/sites/$SITE" ] && [ ! -L "$B/sites/$SITE" ]; then
        echo "ATENCAO: o site esta dentro deste container e nao em $DADOS. Nada sera apagado."
        cd "$B"
        exec bench start
    fi
    # Montagem interrompida pela metade: refaz o bench (os dados estao nos volumes).
    rm -rf "$B"
fi

sudo chown frappe:frappe "$DADOS"

# Cliente MariaDB novo exige SSL; o servidor 10.8 nao tem -> desliga SSL no cliente
printf '[client]\nskip-ssl\n' > ~/.my.cnf

echo "Aguardando o MariaDB..."
until mariadb -h mariadb -uroot -p123 -e "select 1" > /dev/null 2>&1; do sleep 2; done

# Sem a pasta guardada, so da para criar o site se nao houver banco nenhum: criar por cima apaga.
if [ ! -f "$GUARDADO/site_config.json" ]; then
    BANCOS=$(mariadb -h mariadb -uroot -p123 -N -e "select schema_name from information_schema.schemata where left(schema_name, 1) = '_'")
    if [ -n "$BANCOS" ]; then
        echo "PARADO: existe um banco ($BANCOS), mas nao a pasta do site em $GUARDADO."
        echo "Nada foi apagado. Restaure a pasta do site no volume site-data."
        echo "Para comecar do zero de proposito, apagando os dados: docker compose down -v"
        exit 1
    fi
fi

echo "Creating new bench..."
cd "$CASA"
bench init --skip-redis-config-generation frappe-bench --version version-15

cd "$B"

# Use containers instead of localhost
bench set-mariadb-host mariadb
bench set-redis-cache-host redis://redis:6379
bench set-redis-queue-host redis://redis:6379
bench set-redis-socketio-host redis://redis:6379

# Remove redis, watch from Procfile
sed -i '/redis/d' ./Procfile
sed -i '/watch/d' ./Procfile

bench get-app crm --branch main

# Panda: troca o codigo do Frappe CRM original pelo deste repositorio (/repo)
# ANTES de criar o site, para o banco nascer com a versao certa.
bash /workspace/rebuild.sh --copy-only

if [ -f "$GUARDADO/site_config.json" ]; then
    echo "Reaproveitando o site guardado: o banco continua como estava."
    ln -s "$GUARDADO" "sites/$SITE"
else
    # Sem --force: se o banco ja existir, o comando falha em vez de apagar.
    bench new-site $SITE \
        --mariadb-root-password 123 \
        --admin-password admin \
        --no-mariadb-socket
    # Guarda fora do container ja aqui, antes de qualquer passo que ainda possa falhar.
    mv "sites/$SITE" "$GUARDADO"
    ln -s "$GUARDADO" "sites/$SITE"
fi

if ! bench --site $SITE list-apps | grep -qw crm; then
    bench --site $SITE install-app crm
fi
bench --site $SITE set-config developer_mode 1
bench --site $SITE set-config mute_emails 1
bench --site $SITE set-config server_script_enabled 1
bench --site $SITE clear-cache
bench use $SITE

# Panda: aplica o codigo local (/repo), migra o banco e reconstroi o frontend
bash /workspace/rebuild.sh

touch "$PRONTO"
exec bench start
