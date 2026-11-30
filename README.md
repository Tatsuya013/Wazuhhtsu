# 🛡️ WazInho

**Personal SIEM | Security Monitoring | Detection Engineering**

![Version](https://img.shields.io/badge/version-0.1.0-blue)
![Wazuh](https://img.shields.io/badge/Wazuh-4.14.11-blue)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED)
![Python](https://img.shields.io/badge/Python-3-3776AB)
![Status](https://img.shields.io/badge/status-development-orange)

## Sobre o projeto

O WazInho é um projeto de laboratório pessoal de Cybersecurity baseado no Wazuh, desenvolvido para centralizar eventos de segurança, monitorar endpoints e construir capacidades de Threat Hunting e Detection Engineering.

A infraestrutura utiliza Docker Compose, scripts Python e configurações versionadas, seguindo princípios de Infrastructure as Code (IaC), isolamento de serviços e proteção de credenciais.

O objetivo é construir um ambiente de segurança modular, reproduzível e independente de uma distribuição Linux específica no host, permitindo estudar e validar técnicas defensivas em ambientes próprios ou autorizados.

## Objetivos

- Centralizar eventos de segurança em um SIEM local.
- Monitorar endpoints Windows, máquinas virtuais, WSL e containers Docker.
- Integrar telemetria do Sysmon e Windows Event Logs.
- Desenvolver regras de detecção e investigar indicadores de comprometimento.
- Automatizar a preparação e o deployment da infraestrutura.
- Documentar evidências e procedimentos de investigação.

## Arquitetura

```mermaid
flowchart TD
    B[Navegador local] -->|HTTPS 443| D[Wazuh Dashboard]
    subgraph Docker[Docker Desktop - Single Node]
        D -->|HTTPS 9200| I[Wazuh Indexer]
        D -->|HTTPS 55000| M[Wazuh Manager]
        M -->|Filebeat e Indexer Connector| I
    end
    subgraph Future[Coleta planejada]
        S[Sysmon e Windows Event Logs] -.-> A[Wazuh Agent Windows]
        A -.->|TCP 1514| M
        V[VMs e WSL] -.-> M
        C[Telemetria Docker] -.-> M
    end
```

As linhas tracejadas representam integrações planejadas, ainda não validadas.

| Componente | Responsabilidade |
| --- | --- |
| Wazuh Manager | Recepção, análise e correlação de eventos de segurança |
| Wazuh Indexer | Indexação, armazenamento e consulta de dados |
| Wazuh Dashboard | Visualização, investigação e administração |
| Wazuh Agent | Coleta de eventos nos endpoints (planejado) |
| Sysmon | Telemetria detalhada do Windows (planejado) |

## Stack tecnológica

- Wazuh 4.14.11 — distribuição oficial Docker em single-node.
- Docker Desktop e Docker Compose.
- Windows 11 com backend WSL2 (sem dependência do Kali Linux).
- Python, bcrypt, PyYAML e cryptography.
- Git e Git Submodules.
- TLS e controle de acesso baseado em funções (RBAC).

## Estrutura do repositório

```text
.
├── wazuh/                         # Submódulo oficial wazuh-docker
│   └── single-node/
├── scripts/
│   ├── configure_credentials.py   # Geração de hashes bcrypt
│   └── validate_certificates.py   # Validação dos certificados TLS
├── secrets/                       # Configurações sensíveis (ignorado)
├── .env                           # Credenciais locais (ignorado)
├── .gitignore
├── .gitmodules
├── docker-compose.override.yml    # Customizações locais
├── requirements.txt
└── README.md
```

## Requisitos

Ambiente de referência: Windows 11, 16 GB de RAM e Docker Desktop com aproximadamente 8 GiB disponíveis para o backend Linux. Esses valores representam o ambiente de desenvolvimento, não requisitos mínimos certificados.

- Git e Python 3 com suporte a ambientes virtuais.
- Docker Desktop em execução, com Docker Compose compatível com `!override` e `!reset`.
- Virtualização habilitada e espaço em disco suficiente para imagens, volumes e índices.
- `vm.max_map_count` de pelo menos 262144 no backend Linux do Docker.

## Instalação

> Procedimento de referência para PowerShell no Windows. A reprodução completa em uma máquina limpa ainda precisa ser validada.

### 1. Clonar o projeto

Substitua `<URL_DO_REPOSITORIO>` pela URL real do seu repositório.

```powershell
git clone --recurse-submodules <URL_DO_REPOSITORIO>
cd <PASTA_DO_REPOSITORIO>
git submodule update --init --recursive
```

### 2. Preparar o ambiente Python

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

### 3. Configurar credenciais

Crie um arquivo `.env` na raiz do projeto com a estrutura abaixo. Substitua os valores de exemplo por três senhas fortes, distintas e geradas localmente. Para compatibilidade com os scripts e o Compose, utilize letras, números e caracteres como `!@%_-`.

```dotenv
INDEXER_USERNAME=admin
INDEXER_PASSWORD=SUBSTITUIR_POR_SENHA_FORTE
DASHBOARD_USERNAME=kibanaserver
DASHBOARD_PASSWORD=SUBSTITUIR_POR_OUTRA_SENHA_FORTE
API_USERNAME=wazuh-wui
API_PASSWORD=SUBSTITUIR_POR_TERCEIRA_SENHA_FORTE
```

```powershell
New-Item -ItemType Directory -Force secrets | Out-Null
python scripts/configure_credentials.py
```

O script prepara os hashes bcrypt dos usuários do Indexer em `secrets/internal_users.yml`. A credencial da API do Manager é independente e fornecida pela configuração do deployment.

Não execute novamente a geração de hashes em um ambiente ativo como procedimento de rotação de senhas: a atualização do banco de segurança existente exige um procedimento próprio.

### 4. Gerar e validar certificados TLS

```powershell
docker compose -f wazuh/single-node/generate-indexer-certs.yml run --rm generator
python scripts/validate_certificates.py
```

O script verifica assinaturas diretas, correspondência entre chaves privadas e certificados, validade temporal e identidades DNS dos serviços. Não substitui uma auditoria PKI completa.

### 5. Validar e iniciar a infraestrutura

```powershell
$composeArgs = @('--env-file', '.env', '-f', 'wazuh/single-node/docker-compose.yml', '-f', 'docker-compose.override.yml')

docker compose @composeArgs config --quiet
docker compose @composeArgs up -d
docker compose @composeArgs ps
```

### 6. Acessar o Dashboard

- URL: https://localhost
- Usuário: `admin`
- Senha: valor de `INDEXER_PASSWORD` no `.env`.

O navegador pode apresentar um aviso de confiança ou identidade TLS devido aos certificados locais. Não desabilite globalmente a validação de certificados. A configuração de confiança e identidade para o navegador ainda precisa ser refinada.

A primeira inicialização pode demorar enquanto o Indexer prepara os índices e o Manager inicializa suas bases internas.

## Portas e isolamento

| Porta | Serviço | Exposição |
| --- | --- | --- |
| 443/TCP | Dashboard | 127.0.0.1 |
| 1514/TCP | Comunicação dos agentes | 127.0.0.1 |
| 1515/TCP | Enrollment dos agentes | 127.0.0.1 |
| 9200/TCP | Indexer | Rede interna Docker |
| 55000/TCP | API do Manager | Rede interna Docker |

O monitoramento de VMs e endpoints remotos exigirá uma configuração de conectividade específica, com regras de firewall e escopo de acesso restritos.

## Operação e troubleshooting

Na raiz do projeto, com `$composeArgs` definido conforme a instalação:

```powershell
docker compose @composeArgs ps
docker compose @composeArgs logs --tail 50
docker stats --no-stream
```

Consultar a saúde do Indexer com validação TLS e senha solicitada interativamente:

```powershell
docker exec -it single-node-wazuh.indexer-1 curl `
  --cacert /usr/share/wazuh-indexer/config/certs/root-ca.pem `
  -u admin --max-time 60 `
  'https://wazuh.indexer:9200/_cluster/health?pretty'
```

| Sintoma | Investigação |
| --- | --- |
| HTTP 401 | Validar credenciais e configuração efetiva do serviço |
| HTTP 500/503 | Verificar logs do Dashboard e disponibilidade do Indexer |
| Cluster yellow | Investigar shards em inicialização ou réplicas não alocadas |
| Cluster red | Investigar shards primários indisponíveis |
| Timeouts | Verificar tarefas pendentes, JVM, CPU e I/O |

Durante o primeiro deployment, foram observados timeouts de criação de índices e erros 401/500/503. As três credenciais foram validadas diretamente nos serviços e o acesso ao Dashboard foi posteriormente obtido. A causa definitiva dos erros iniciais e a estabilidade prolongada ainda não foram confirmadas.

Para interromper os serviços preservando os volumes:

```powershell
docker compose @composeArgs stop
```

Para retomá-los:

```powershell
docker compose @composeArgs start
```

Evite `docker compose down -v` sem planejamento: esse comando remove volumes e pode destruir dados e configurações persistentes.

## Segurança

- Credenciais locais separadas para `admin`, `kibanaserver` e `wazuh-wui`.
- Hashes bcrypt para os usuários internos do Indexer.
- Certificados TLS gerados localmente e validados por Python.
- Portas publicadas restritas ao loopback.
- Segredos, chaves privadas e arquivos locais excluídos do versionamento.
- Revisão do conteúdo staged e do histórico antes de publicar o repositório.

A ausência de credenciais padrão remanescentes, a proteção das chaves das CAs, a política de retenção e a configuração de confiança TLS do navegador ainda precisam ser auditadas. O ambiente não deve ser considerado production-ready.

## Roadmap

| Versão proposta | Marco | Status |
| --- | --- | --- |
| v0.1.0 | Core Infrastructure — Docker, credenciais, TLS e Dashboard | Deployment funcional |
| v0.2.0 | Endpoint Monitoring — Agent, Sysmon e Windows Event Logs | Planejado |
| v0.3.0 | Container & VM Monitoring — Docker, WSL e VMs | Planejado |
| v0.4.0 | Detection Engineering — regras, alertas e Threat Hunting | Planejado |
| v0.5.0 | Automated Deployment — instalação reproduzível | Planejado |
| v1.0.0 | Stable Release — testes, documentação e hardening | Planejado |

## Referências

- [Wazuh — documentação oficial](https://documentation.wazuh.com/)
- [Wazuh Docker — repositório upstream](https://github.com/wazuh/wazuh-docker)
- [Docker Compose](https://docs.docker.com/compose/)
- [Microsoft Sysmon](https://learn.microsoft.com/sysinternals/downloads/sysmon)
- [MITRE ATT&CK](https://attack.mitre.org/)

## Uso responsável e licenciamento

Projeto educacional voltado à segurança defensiva, pesquisa e experimentação em ambientes próprios ou explicitamente autorizados. Não é um produto oficial do Wazuh.

Os componentes de terceiros permanecem sujeitos às respectivas licenças. A licença do código próprio do WazInho ainda precisa ser definida.
