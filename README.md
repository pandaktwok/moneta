# Moneta

**Gestão de projetos com cronograma de pagamentos**, em português (pt-BR), para organizações que precisam acompanhar em um só lugar o andamento dos projetos, o dinheiro que entra e sai e a conversa com fornecedores e clientes.

> Antes chamada **PandaProject** · fork de código aberto do [Frappe CRM](https://github.com/frappe/crm) · licença AGPL-3.0

## O que ela faz

- **Projetos com cronograma de pagamentos:** linhas por fornecedor, parcelas com vencimento e valor previsto e pago, modos de cálculo (total da linha, por parcela, variável), edital e tag do recurso.
- **Painel financeiro do projeto:** próximo pagamento, pedido de nota pronto para copiar ou enviar por WhatsApp e e-mail de recebimento da nota por projeto.
- **Arquivos dos pagamentos:** comprovante e nota fiscal unidos em um PDF, organizados por fornecedor e parcela, com download em ZIP.
- **Painel de gestão:** totais de projetos, valores, fornecedores, previsto × pago, atividades e relatório para imprimir.
- **WhatsApp e Instagram:** WhatsApp pela [Evolution API](https://github.com/EvolutionAPI/evolution-api) ou pela API oficial da Meta, Instagram pela Meta; histórico ligado a contatos e projetos.
- **Cadastro de fornecedores:** mostra o que falta, pede os dados pela conversa e sugere o que reconhecer nas respostas.
- **Caixa de entrada de e-mail** com várias contas (Gmail, Outlook, Hostinger e outras).
- **Google Drive e Agenda,** calendário e tarefas ligados aos projetos.
- **Agente de ajuda com IA** (compatível com OpenAI, Claude ou Gemini) e endpoint MCP.
- **LGPD:** origem do contato, base legal, data de consentimento e política de privacidade.
- Interface em português do Brasil e valores em reais.

## Novidades (novembro de 2026)

- Novo nome e nova marca: **Moneta**.
- **Entrada pelo [Janus](https://github.com/pandaktwok/janus):** com ele ligado, a Moneta não pede senha, e sair ou perder o acesso no Janus encerra a sessão aqui.
- WhatsApp, Instagram e e-mail abrem **dentro do Janus**, com a mesma conexão.
- Quem o Janus deixa entrar (administração e Financeiro) vê todas as contas de e-mail e abre os anexos.
- Etiquetas de recurso (FIA, FMI, Estadual) e exportação dos números para a visão geral do Janus.
- Correção da tela de Conexões.
- Proteção na produção: o programa não recria o site quando já existe um banco.

## Atualizar uma instalação do PandaProject

Os dados continuam: banco, arquivos e conexões são os mesmos. A atualização só acrescenta campos.

```bash
docker compose exec app bench --site SEU-DOMINIO backup --with-files
git pull
docker compose up -d --build
```

Cuidados:

- **Não renomeie o projeto do Docker.** Ele continua se chamando `pandaproject` no `docker-compose.yml` de propósito: os volumes com os dados levam esse nome.
- **Mantenha o `SITE_NAME`** (o domínio). A pasta do site guarda a chave que abre as senhas das conexões.
- **Nunca use `docker compose down -v`** nem apague os volumes.
- Guarde uma cópia do backup fora do servidor.

Os passos completos estão em [DEPLOY.md](DEPLOY.md). O nome interno `panda` continua em pastas e módulos (`crm/panda/`), para não quebrar o que já está instalado.

## Ligar ao Janus

Sem a configuração abaixo, o login por senha continua como antes. Para o Janus passar a ser a única entrada:

```bash
docker compose exec app bench --site SEU-DOMINIO set-config janus_shared_secret "<o mesmo segredo do Janus>"
docker compose exec app bench --site SEU-DOMINIO set-config janus_url "https://ENDERECO-DO-JANUS"
```

- Cadastre no Janus cada pessoa com o **mesmo e-mail** que ela usa aqui; com outro e-mail nasce uma conta nova.
- Quem administra a Moneta precisa ser administrador no Janus.
- Janus e Moneta precisam estar no mesmo domínio (por exemplo, `janus.exemplo.org` e `moneta.exemplo.org`).
- Para manutenção, o login por senha volta com `set-config janus_permitir_senha 1` (retire depois).

## Como rodar

**Produção (VPS com Docker):** veja [DEPLOY.md](DEPLOY.md).

```bash
cp .env.example .env     # edite domínio e senhas
docker compose up -d --build
```

**Desenvolvimento local:** a pasta [`dev/`](dev) tem o ambiente em Docker (`docker compose up`, depois `rebuild.sh` a cada alteração).

Os documentos de ajuda ficam em `crm/panda/ajuda/`; o código próprio fica em `crm/panda/` e em `frontend/src`.

## Estado do projeto

As integrações que dependem de chaves externas (Google, Meta, e-mail, WhatsApp e IA) pedem teste com as contas reais. Use com cuidado em produção e faça backup.

## Créditos e licença

- Base: [Frappe CRM](https://github.com/frappe/crm) © Frappe Technologies Pvt. Ltd., sob [GNU AGPL-3.0](LICENSE). Todo o crédito do núcleo vai para a equipe e a comunidade do Frappe.
- Como é um derivado, a Moneta também é distribuída sob **AGPL-3.0**: quem oferecer o programa pela rede deve disponibilizar o código-fonte, incluindo as modificações.
- Mantida por [@pandaktwok](https://github.com/pandaktwok). A primeira instituição usuária é a Sociedade Cultural Cruzeiro do Sul (SCCS), de Criciúma/SC.

### Visual e telas de e-mail e calendário

O visual e o desenho das telas de **E-mail** e **Calendário** são inspirados no [Mailflare](https://github.com/hieunc229/mailflare) (AGPL-3.0), reescritos em Vue sobre o backend do Frappe. As contas continuam sendo as do Frappe (IMAP/SMTP, Gmail, Outlook, Hostinger), com várias caixas de entrada ao mesmo tempo.
