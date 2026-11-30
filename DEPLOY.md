# Moneta — Deploy na VPS

## Instalação nova

1. Aponte o DNS do seu domínio (registro A) para o IP da VPS. Portas 80 e 443 abertas.
2. Instale Docker e Docker Compose na VPS.
3. `git clone https://github.com/pandaktwok/moneta.git && cd moneta`
4. `cp .env.example .env` e edite: `SITE_NAME` (domínio) e senhas.
5. `docker compose up -d --build` (o primeiro build demora vários minutos).
6. Acesse `https://SEU-DOMINIO/crm` com o usuário `Administrator` e a senha `ADMIN_PASSWORD`.
7. Em Configurações > Conexões, preencha a Evolution API e o "Endereço público" = `https://SEU-DOMINIO` (o webhook do WhatsApp passa a funcionar).

## Atualizar (inclusive de uma instalação do PandaProject)

Na pasta em que o programa já está instalado, sem criar outra:

```bash
docker compose exec app bench --site SEU-DOMINIO backup --with-files
git pull
docker compose up -d --build
```

- Copie o backup para fora do servidor antes do `git pull`. Os arquivos ficam em `sites/SEU-DOMINIO/private/backups`.
- O projeto do Docker continua `pandaproject`: os volumes `mariadb-data` e `sites` dependem desse nome.
- Não troque o `SITE_NAME`.
- Nunca use `docker compose down -v`.

Se o contêiner parar com a mensagem **"PARADO: ja existe um banco"**, nada foi apagado: confira o `SITE_NAME` e o volume `sites`. A pasta do site precisa voltar (restaure-a do backup).

## Ligar ao Janus

Veja a seção "Ligar ao Janus" do [README](README.md).

A pasta `dev/` é o ambiente local de desenvolvimento (Windows).
