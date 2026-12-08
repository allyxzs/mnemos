<div align="center">
  <img src="src/mnemos/web/mark.svg" alt="Símbolo Mnemos: um M em camadas com um ponto dourado de memória" width="86" />

  # Mnemos 3

  ### Uma memória local. Muitas conexões.

  **Mnemos** é um motor de memória cognitiva para agentes: registra conhecimento, conecta fatos, recupera contexto e verifica a integridade do arquivo sem depender de um serviço remoto.

  <p>
    <img src="https://img.shields.io/badge/release-3.0.0-B19AFF?style=for-the-badge" alt="Release 3.0.0" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-8CE8DB?style=for-the-badge&logo=python&logoColor=10131c" alt="Python 3.10 ou superior" />
    <img src="https://img.shields.io/badge/storage-SQLite%20WAL-F1C47B?style=for-the-badge" alt="SQLite WAL" />
    <img src="https://img.shields.io/badge/license-MIT-9DE0AD?style=for-the-badge" alt="Licença MIT" />
  </p>

  <a href="#observatory">Observatory</a> · <a href="#memoria-em-camadas">Memória</a> · <a href="#inicie">Inicie</a> · <a href="#api-local">API local</a>
</div>

<br />

<div align="center">
  <img src="assets/observatory-preview.png" alt="Prévia ilustrada do Mnemos Observatory, com busca híbrida, cartões de memória e estado do ledger" width="100%" />
</div>

<div align="center"><sub>Mnemos Observatory: veja o que foi guardado, como os fatos se conectam e se o ledger permanece íntegro.</sub></div>

## Conhecimento que ganha estrutura

Mnemos combina memória de trabalho, lembranças episódicas e conhecimento semântico. Cada registro recebe uma representação determinística; a busca combina proximidade vetorial, relevância lexical BM25, retenção e ativação no grafo de relações.

O arquivo continua no seu computador. O painel da versão 3 oferece uma forma visual de interagir com o motor sem trocar a CLI por uma caixa-preta.

## Mnemos Observatory

<div align="center">
  <img src="assets/mnemos-orbit.gif" alt="Animação conceitual do ciclo de memória: capturar, conectar, recuperar e auditar" width="92%" />
</div>

<p align="center"><sub>Capturar → conectar → recuperar → auditar.</sub></p>

O Observatory é um painel web local para:

- registrar memórias com importância configurável;
- associar relações semânticas no formato sujeito, relação e objeto;
- buscar lembranças com o recall Quad-Fusion e comparar scores;
- explorar registros recentes e as camadas L1, L2 e L3;
- verificar a cadeia Merkle e reparar conteúdo alterado em memória;
- exportar memórias e relações para JSON.

## Memória em camadas

| Camada | Papel |
| --- | --- |
| **L1 · Working** | Fatos recentes e ativos, mantidos na janela de trabalho. |
| **L2 · Episodic** | Eventos que saíram da janela ativa e continuam disponíveis à recuperação. |
| **L3 · Semantic** | Conhecimento que ganha força com uso e relações explícitas no grafo. |

O recall pondera quatro sinais: similaridade vetorial, relevância BM25, retenção temporal e ativação semântica. A consolidação pode mesclar registros semelhantes e remover lembranças episódicas de baixa retenção.

## O que há de novo na versão 3

- **Painel Observatory:** nova interface local para ingestão, busca, estado do arquivo, auditoria e exportação.
- **API HTTP local:** endpoints para conectar ferramentas e interfaces locais.
- **Privacidade por padrão:** o servidor escuta em `127.0.0.1`; sem scripts externos, CORS ou dependência de nuvem.
- **Chave de integridade local:** o primeiro início cria uma chave aleatória ao lado do banco, com permissões restritas; instalações com banco legado preservam a chave antiga para manter a validação.
- **Entradas defensivas:** limite de corpo JSON, validação de tipos, limites de busca e resposta controlada a payloads rejeitados pelo sanitizer.
- **Compatibilidade da API Python:** `MnemosEngineV2` continua disponível, e `MnemosEngine` oferece um nome simples para projetos novos.

O motor também mantém o recall híbrido, a memória SQLite em modo WAL, a detecção de conflitos dialéticos, o sanitizer contra memory poisoning e a recuperação do estado verificado.

## Inicie

**Requisitos:** Python 3.10 ou superior.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
mnemos serve
```

Abra `http://127.0.0.1:8765`. Banco e chave de integridade ficam em `~/.local/share/mnemos/` por padrão. O caminho pode ser escolhido com `--db`:

```bash
mnemos serve --port 8765 --db ./data/mnemos.sqlite3
```

Para se conectar à rede, informe `--host` explicitamente. O painel não inclui autenticação; para acesso fora da máquina local, coloque-o atrás de uma camada autenticada e protegida.

## CLI

```bash
mnemos demo       # explora ingestão, conflitos, recall e auto-cura
mnemos audit      # executa uma auditoria criptográfica rápida
mnemos benchmark  # mede ingestão e busca híbrida
mnemos serve      # abre o Observatory local
```

## API local

| Rota | Ação |
| --- | --- |
| `GET /api/v1/health` | Estado, contagens, integridade e raiz atual. |
| `GET /api/v1/stats` | Estatísticas por camada e relações. |
| `GET /api/v1/memories?limit=30` | Lista registros recentes. O limite varia de 1 a 100. |
| `POST /api/v1/memories` | Armazena uma lembrança e relações opcionais. |
| `POST /api/v1/recall` | Executa uma busca Quad-Fusion. |
| `POST /api/v1/audit` | Verifica a cadeia e tenta reparar nós alterados. |
| `GET /api/v1/export` | Exporta memórias, relações e estado em JSON. |

Exemplo de ingestão:

```json
{
  "content": "O serviço de relatórios foi migrado para o cluster leste.",
  "importance": 0.8,
  "triplets": [["relatorios", "usa_cluster", "leste"]]
}
```

## Arquitetura

```mermaid
flowchart TD
    Input[Entrada local] --> Guard[Sanitizer]
    Guard --> Engine[Motor de memória]
    Engine --> Search[Recall Quad-Fusion]
    Engine --> Ledger[Ledger Merkle]
    Engine --> Store[SQLite WAL]
    Search --> UI[Observatory]
    Ledger --> UI
    Store --> UI
```

## Qualidade

```bash
ruff check src/ tests/
pytest -v
```

## Licença

MIT — consulte [`LICENSE`](LICENSE).

<div align="center"><br /><sub>Mnemos 3 · um arquivo de memória que você pode inspecionar.</sub></div>
<div align="center">
  <img src="src/mnemos/web/mark.svg" alt="Símbolo Mnemos: um M em camadas com um ponto dourado de memória" width="86" />

  # Mnemos 3

  ### Uma memória local. Muitas conexões.

  **Mnemos** é um motor de memória cognitiva para agentes: registra conhecimento, conecta fatos, recupera contexto e verifica a integridade do arquivo sem depender de um serviço remoto.

  <p>
    <img src="https://img.shields.io/badge/release-3.0.0-B19AFF?style=for-the-badge" alt="Release 3.0.0" />
    <img src="https://img.shields.io/badge/Python-3.10%2B-8CE8DB?style=for-the-badge&logo=python&logoColor=10131c" alt="Python 3.10 ou superior" />
    <img src="https://img.shields.io/badge/storage-SQLite%20WAL-F1C47B?style=for-the-badge" alt="SQLite WAL" />
    <img src="https://img.shields.io/badge/license-MIT-9DE0AD?style=for-the-badge" alt="Licença MIT" />
  </p>

  <a href="#observatory">Observatory</a> · <a href="#memoria-em-camadas">Memória</a> · <a href="#inicie">Inicie</a> · <a href="#api-local">API local</a>
</div>

<br />

<div align="center">
  <img src="assets/observatory-preview.png" alt="Prévia ilustrada do Mnemos Observatory, com busca híbrida, cartões de memória e estado do ledger" width="100%" />
</div>

<div align="center"><sub>Mnemos Observatory: veja o que foi guardado, como os fatos se conectam e se o ledger permanece íntegro.</sub></div>

## Conhecimento que ganha estrutura

Mnemos combina memória de trabalho, lembranças episódicas e conhecimento semântico. Cada registro recebe uma representação determinística; a busca combina proximidade vetorial, relevância lexical BM25, retenção e ativação no grafo de relações.

O arquivo continua no seu computador. O painel da versão 3 oferece uma forma visual de interagir com o motor sem trocar a CLI por uma caixa-preta.

## Mnemos Observatory

<div align="center">
  <img src="assets/mnemos-orbit.gif" alt="Animação conceitual do ciclo de memória: capturar, conectar, recuperar e auditar" width="92%" />
</div>

<p align="center"><sub>Capturar → conectar → recuperar → auditar.</sub></p>

O Observatory é um painel web local para:

- registrar memórias com importância configurável;
- associar relações semânticas no formato sujeito, relação e objeto;
- buscar lembranças com o recall Quad-Fusion e comparar scores;
- explorar registros recentes e as camadas L1, L2 e L3;
- verificar a cadeia Merkle e reparar conteúdo alterado em memória;
- exportar memórias e relações para JSON.

## Memória em camadas

| Camada | Papel |
| --- | --- |
| **L1 · Working** | Fatos recentes e ativos, mantidos na janela de trabalho. |
| **L2 · Episodic** | Eventos que saíram da janela ativa e continuam disponíveis à recuperação. |
| **L3 · Semantic** | Conhecimento que ganha força com uso e relações explícitas no grafo. |

O recall pondera quatro sinais: similaridade vetorial, relevância BM25, retenção temporal e ativação semântica. A consolidação pode mesclar registros semelhantes e remover lembranças episódicas de baixa retenção.

## O que há de novo na versão 3

- **Painel Observatory:** nova interface local para ingestão, busca, estado do arquivo, auditoria e exportação.
- **API HTTP local:** endpoints para conectar ferramentas e interfaces locais.
- **Privacidade por padrão:** o servidor escuta em `127.0.0.1`; sem scripts externos, CORS ou dependência de nuvem.
- **Chave de integridade local:** o primeiro início cria uma chave aleatória ao lado do banco, com permissões restritas; instalações com banco legado preservam a chave antiga para manter a validação.
- **Entradas defensivas:** limite de corpo JSON, validação de tipos, limites de busca e resposta controlada a payloads rejeitados pelo sanitizer.
- **Compatibilidade da API Python:** `MnemosEngineV2` continua disponível, e `MnemosEngine` oferece um nome simples para projetos novos.

O motor também mantém o recall híbrido, a memória SQLite em modo WAL, a detecção de conflitos dialéticos, o sanitizer contra memory poisoning e a recuperação do estado verificado.

## Inicie

**Requisitos:** Python 3.10 ou superior.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
mnemos serve
```

Abra `http://127.0.0.1:8765`. Banco e chave de integridade ficam em `~/.local/share/mnemos/` por padrão. O caminho pode ser escolhido com `--db`:

```bash
mnemos serve --port 8765 --db ./data/mnemos.sqlite3
```

Para se conectar à rede, informe `--host` explicitamente. O painel não inclui autenticação; para acesso fora da máquina local, coloque-o atrás de uma camada autenticada e protegida.

## CLI

```bash
mnemos demo       # explora ingestão, conflitos, recall e auto-cura
mnemos audit      # executa uma auditoria criptográfica rápida
mnemos benchmark  # mede ingestão e busca híbrida
mnemos serve      # abre o Observatory local
```

## API local

| Rota | Ação |
| --- | --- |
| `GET /api/v1/health` | Estado, contagens, integridade e raiz atual. |
| `GET /api/v1/stats` | Estatísticas por camada e relações. |
| `GET /api/v1/memories?limit=30` | Lista registros recentes. O limite varia de 1 a 100. |
| `POST /api/v1/memories` | Armazena uma lembrança e relações opcionais. |
| `POST /api/v1/recall` | Executa uma busca Quad-Fusion. |
| `POST /api/v1/audit` | Verifica a cadeia e tenta reparar nós alterados. |
| `GET /api/v1/export` | Exporta memórias, relações e estado em JSON. |

Exemplo de ingestão:

```json
{
  "content": "O serviço de relatórios foi migrado para o cluster leste.",
  "importance": 0.8,
  "triplets": [["relatorios", "usa_cluster", "leste"]]
}
```

## Arquitetura

```mermaid
flowchart TD
    Input[Entrada local] --> Guard[Sanitizer]
    Guard --> Engine[Motor de memória]
    Engine --> Search[Recall Quad-Fusion]
    Engine --> Ledger[Ledger Merkle]
    Engine --> Store[SQLite WAL]
    Search --> UI[Observatory]
    Ledger --> UI
    Store --> UI
```

## Qualidade

```bash
ruff check src/ tests/
pytest -v
```

## Licença

MIT — consulte [`LICENSE`](LICENSE).

<div align="center"><br /><sub>Mnemos 3 · um arquivo de memória que você pode inspecionar.</sub></div>
