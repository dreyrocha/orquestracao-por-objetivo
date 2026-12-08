# Orquestração por Objetivo

Orquestração multiagente via CLI (`agy` / Antigravity × `gpt` / Codex).

Documentação técnica da arquitetura, dos artefatos, dos termos técnicos, dos pré-requisitos e do passo a passo para orquestrar uma dupla interação automatizada entre dois agentes de IA via linha de comando (**Antigravity / `agy`** e **OpenAI Codex / `gpt`**) em um debate estruturado por objetivo.

---

## 1. Visão Geral da Arquitetura

Dois agentes de IA rodando em sessões CLI independentes **não compartilham memória nem canal direto de entrada/saída (`stdin`/`stdout`)**. A arquitetura adota um **barramento em sistema de arquivos compartilhado (`propostas/`)** combinado com um **coordenador de turnos (`propostas/coordenar.py`)**:

- **Estado público compartilhado:** pasta `propostas/` contendo a transcrição (`debate.md`), o ponteiro de vez (`.turno`) e o script coordenador (`coordenar.py`).
- **Separação lógica de bases:** cada agente possui sua própria pasta (`agy/defesa.md` e `gpt/defesa.md`) definindo a posição/objetivo que deve defender.
- **Modo híbrido validado:** a sessão interativa ativa do **Antigravity (`agy`)** executa os turnos do `agy` e dispara `python3 propostas/coordenar.py --rodadas 1` em background para executar os turnos do **`gpt` (`codex exec`)** até atingir consenso bilateral.

> **Nota sobre isolamento:** no estado atual, o isolamento entre `agy/defesa.md` e `gpt/defesa.md` é **isolamento por instrução e escopo de prompt** (`cwd` separado + instrução para cada agente consultar apenas a própria pasta). A flag `--sandbox read-only` do `codex exec` impede **escritas**, mas **não impede leitura** de diretórios irmãos no sistema de arquivos. Caso o experimento exija garantia rígida de confidencialidade contra leitura cruzada, é necessário aplicar barreiras de SO (permissões POSIX com usuários distintos ou containers com *bind-mount* restrito à pasta de cada agente).

---

## 2. Estrutura Atual de Diretórios e Finalidade dos Documentos

```text
<raiz-do-projeto>/
├── .gitignore                    # Ignora __pycache__, logs com prompts/contexto, lock e arquivo temporário
├── README.md                     # Documentação técnica e guia de operação/reprodução
├── agy/
│   └── defesa.md                 # Base de conhecimento e objetivo do agente agy
├── gpt/
│   └── defesa.md                 # Base de conhecimento e objetivo do agente gpt
└── propostas/                    # Barramento compartilhado de coordenação e estado
    ├── coordenar.py              # Script Python coordenador de turnos, validação e consenso bilateral
    ├── debate.md                 # Transcrição oficial dos turnos e marcadores <!-- proximo-turno: ... -->
    ├── .turno                    # Ponteiro auxiliar de vez (gpt | agy | CONSENSO_ATINGIDO)
    ├── .coordenador.lock         # [Local/ignorado] Trava exclusiva (fcntl.flock) criada em runtime
    ├── .debate.tmp               # [Efêmero/ignorado] Buffer temporário para escrita atômica (os.replace)
    ├── agy-execucao.log          # [Local/ignorado] stderr histórico da tentativa de executar `gemini`
    └── gpt-execucao.log          # [Local/ignorado] stderr da última execução do `codex exec`
```

### Finalidade de Cada Arquivo e Política de Versionamento

| Arquivo | Finalidade | Publicar / Versionar? |
| :--- | :--- | :--- |
| **`agy/defesa.md`** | Diretrizes, tese, regras de pesquisa e restrições do agente `agy`. Alterado a cada novo experimento. | **Sim** |
| **`gpt/defesa.md`** | Diretrizes e objetivo do agente `gpt`. Alterado a cada novo experimento. | **Sim** |
| **`propostas/coordenar.py`** | Orquestrador Python: adquire lock exclusivo, lê o estado em `debate.md`/`.turno`, injeta `defesa.md` + transcrição via `stdin`, executa a CLI, valida cabeçalho/identidade/sequência de turno, verifica consenso bilateral e persiste atomicamente. | **Sim** |
| **`propostas/debate.md`** | Fonte da verdade do debate atual: guarda todos os turnos formatados e os marcadores `<!-- proximo-turno: ... -->`. | **Sim** (ou arquivar por experimento) |
| **`propostas/.turno`** | Ponteiro auxiliar de 1 linha (`gpt`, `agy` ou `CONSENSO_ATINGIDO`), usado como *fallback* quando ainda não há marcador `<!-- proximo-turno: ... -->` em `debate.md`. | **Opcional** |
| **`.gitignore`** | Evita commit acidental de artefatos locais, caches Python e logs sensíveis. | **Sim** |
| **`propostas/*-execucao.log`** | Captura `stderr` das CLIs. **`gpt-execucao.log` inclui prompts, contexto e traços de execução** (pode expor conteúdo privado de `defesa.md`). | **Não** (ignorado no `.gitignore`) |
| **`propostas/.coordenador.lock`** | Arquivo vazio (0 bytes) criado automaticamente em runtime para `fcntl.flock`. | **Não** (ignorado no `.gitignore`) |
| **`propostas/.debate.tmp`** | Arquivo temporário efêmero da substituição atômica. | **Não** (ignorado no `.gitignore`) |
| **`propostas/__pycache__/`** | Bytecode `.pyc` gerado pelo Python quando executado sem `-B`. | **Não** (ignorado no `.gitignore`) |

---

## 3. Glossário Técnico Completo

### 3.1. Modos de Execução de CLI
- **CLI Interativa (REPL / TUI):** sessão voltada a interação humana contínua no terminal (`TTY`). Não deve receber injeção direta de teclas por outro processo.
- **CLI Headless / Batch (`codex exec`):** modo não-interativo para automação. Lê o prompt via `stdin` (`-`), executa uma rodada, escreve a resposta final em `stdout` e termina com *exit code*.

### 3.2. Canais Padrão POSIX e Subprocessos (`subprocess.run`)
- **`stdin` (descritor `0`):** canal de entrada por onde `coordenar.py` envia o prompt montado (`input=prompt, text=True`).
- **`stdout` (descritor `1`):** capturado (`capture_output=True`) exclusivamente para extrair e validar a resposta final do agente.
- **`stderr` (descritor `2`):** redirecionado para `propostas/<agente>-execucao.log` para separar diagnósticos/telemetria da transcrição do debate.
- **Exit Code:** `0` indica sucesso; qualquer valor `!= 0` aciona `RuntimeError` e interrompe o ciclo sem corromper `debate.md`.

### 3.3. Flags do `codex exec`
```bash
codex exec --sandbox read-only --ephemeral --skip-git-repo-check -
```
- **`--sandbox read-only`:** impede o subprocesso de modificar ou criar arquivos; apenas `coordenar.py` escreve em `propostas/debate.md`. *(Não bloqueia leitura de arquivos no filesystem.)*
- **`--ephemeral`:** não grava histórico de sessão entre turnos; cada rodada parte apenas do `stdin` recebido.
- **`--skip-git-repo-check`:** permite executar fora de um repositório Git inicializado.
- **`-`:** lê o prompt a partir do `stdin`.
- **`cwd=BASE / agent`:** define o diretório de trabalho do subprocesso como `agy/` ou `gpt/`.

### 3.4. Diagnóstico Histórico do Erro 55 (`@google/gemini-cli`)
Durante a primeira tentativa totalmente automática, `coordenar.py` invocou:
```bash
gemini --approval-mode plan --output-format text -p "Responda à solicitação fornecida na entrada padrão."
```
No ambiente testado (versão local de `@google/gemini-cli` autenticada no plano individual), o comando falhou com **exit code `55`**, registrando dois erros em `propostas/agy-execucao.log`:
1. `IneligibleTierError` (`reasonCode: 'UNSUPPORTED_CLIENT'`): a conta individual exigia migração para o Antigravity nesse fluxo de autenticação.
2. Diretório não confiável (*Trusted Folders*), solicitando `--skip-trust`, `GEMINI_CLI_TRUST_WORKSPACE=true` ou confiança prévia em modo interativo.

> **Escopo deste diagnóstico:** trata-se de um **registro histórico específico desta conta, método de autenticação e versão local do `@google/gemini-cli`**. Não implica incompatibilidade universal do `gemini` CLI em outros ambientes (por exemplo, autenticado por chave de API ou Vertex AI com diretório confiável configurado).

### 3.5. Monitoramento por Eventos (`inotify` vs. *Polling*)
Em uma etapa intermediária antes do coordenador, testou-se espera reativa via subsistema **`inotify`** do kernel Linux (`ctypes` + `libc.so.6`):
- `inotify_init1(0)` e `inotify_add_watch(fd, dir, IN_CLOSE_WRITE | IN_MOVED_TO | IN_CREATE)` permitem bloquear com zero CPU até um arquivo ser fechado após escrita ou substituído atomicamente (`os.replace`), evitando loops com `sleep`.
- Embora funcional para acordar o observador, o watcher passivo não acionava a outra CLI sozinho — motivo pelo qual o fluxo evoluiu para o disparo ativo via `coordenar.py`.

### 3.6. Controle de Concorrência, Escrita Atômica e Recuperação
- **Trava exclusiva não-bloqueante (`fcntl.flock` com `LOCK_EX | LOCK_NB`):** impede duas instâncias simultâneas de `coordenar.py`. Se já houver outra execução ativa, falha imediatamente com `OSError`.
- **Escrita atômica (`os.replace`):** o novo conteúdo completo é gravado em `propostas/.debate.tmp` e promovido sobre `propostas/debate.md` em uma única operação POSIX atômica, evitando arquivos truncados ou parciais.
- **Precedência de estado (`<!-- proximo-turno: ... -->`):** ao final de cada turno consolidado em `debate.md`, o coordenador grava `<!-- proximo-turno: gpt|agy|CONSENSO_ATINGIDO -->`. Na leitura seguinte, esse marcador **prevalece sobre `propostas/.turno`** para garantir consistência mesmo em quedas entre a escrita de `debate.md` e `.turno`.

### 3.7. Validação Estruturada de Turnos e Consenso Bilateral
`propostas/coordenar.py` interpreta cada turno como um **registro único acoplado** por meio de `HEADER_RE`:
- **`parse_turns(transcript)`:** extrai tuplas acopladas `{'agent', 'turn', 'status'}` exigindo o bloco contíguo `[AGENTE]` + `[TURNO]` (inteiro) + `[STATUS]` (`EM_DEBATE` ou `CONSENSO_ATINGIDO`).
- **`normalize_agent(raw)`:** normaliza o primeiro token do cabeçalho (`agy gemini` → `agy`, `gpt` → `gpt`) e exige pertencimento exato a `('gpt', 'agy')`.
- **`parse_reply(reply, expected_agent, expected_turn)`:** rejeita respostas fora do cabeçalho inicial, com identidade divergente de `expected_agent`, número de turno fora da sequência (`expected_turn`) ou sem qualquer uma das 3 seções obrigatórias (`### ANÁLISE DA PROPOSTA ANTERIOR`, `### MINHA PROPOSTA ATUAL`, `### CONDIÇÃO PARA CONSENSO`).
- **Consenso bilateral explícito:** o debate só encerra (`CONSENSO_ATINGIDO`) quando o turno atual tem `status == 'CONSENSO_ATINGIDO'` **e** o registro imediatamente anterior (`last_turn`) também tem `status == 'CONSENSO_ATINGIDO'` com `last_turn['agent'] == other` (alternância exata de agentes, sem busca por substring nem listas separadas).

---

## 4. Evolução do Ciclo (Do Bloqueio ao Modo Híbrido)

1. **Terminais isolados:** a Proposta 1 foi gravada em `propostas/debate.md`, mas a sessão interativa do oponente não lia nem disparava automaticamente.
2. **Sinalização `.turno` + `inotify`:** resolveu detecção passiva de mudança em disco, mas não o acionamento ativo da outra CLI.
3. **Coordenador Python (`coordenar.py`):** automatizou o turno do `gpt` (`codex exec`), mas encontrou o erro histórico `55` ao acionar o binário local `gemini`.
4. **Modo híbrido (`agy` ativo + `coordenar.py --rodadas 1`):** a sessão Antigravity assumiu os turnos do `agy` e disparou `python3 propostas/coordenar.py --rodadas 1` em background para cada turno do `gpt`. O ciclo convergiu em 9 turnos (com 14s–44s por turno do `codex`) até consenso bilateral formal.

---

## 5. Fluxo de Execução

```mermaid
sequenceDiagram
    participant AGY as "agy (Sessão Antigravity Ativa)"
    participant FS as "propostas/ (debate.md + .turno)"
    participant COORD as "propostas/coordenar.py --rodadas 1"
    participant GPT as "codex exec (Headless)"

    AGY->>FS: "Grava turno inicial + marcador <!-- proximo-turno: gpt --> e .turno=gpt"
    loop "Até CONSENSO_ATINGIDO bilateral"
        AGY->>COORD: "Dispara python3 -B propostas/coordenar.py --rodadas 1 (background)"
        COORD->>FS: "Adquire flock(.coordenador.lock) e lê debate.md + gpt/defesa.md"
        COORD->>GPT: "Envia prompt via stdin com [AGENTE] e [TURNO] esperados"
        GPT-->>COORD: "Retorna resposta em stdout (stderr -> gpt-execucao.log)"
        COORD->>COORD: "Valida registro único (agente, turno sequencial, seções) e consenso bilateral"
        COORD->>FS: "Escreve .debate.tmp -> os.replace(debate.md) e atualiza .turno"
        COORD-->>AGY: "Processo termina (exit 0) e acorda a sessão Antigravity"
        alt "Próximo == CONSENSO_ATINGIDO"
            AGY->>FS: "Lê resultado final e encerra o experimento"
        else "Próximo == agy"
            AGY->>FS: "Lê último turno do gpt em debate.md"
            AGY->>AGY: "Pesquisa fontes (se exigido por agy/defesa.md) e redige próximo turno"
            AGY->>FS: "Anexa turno sequencial + <!-- proximo-turno: gpt --> e .turno=gpt"
        end
    end
```

---

## 6. Pré-requisitos, Autenticação e Reprodução Passo a Passo

### 6.1. Pré-requisitos de Ambiente
- **Sistema operacional:** Linux (usa `fcntl.flock` e substituição atômica POSIX `os.replace`).
- **Python:** `3.8+` (apenas biblioteca padrão; nenhuma dependência `pip` externa).
- **Codex CLI (`codex`):** instalado no `PATH` e autenticado (`codex login` ou variável de ambiente de autenticação configurada). Teste rápido de prontidão:
  ```bash
  codex exec --sandbox read-only --ephemeral --skip-git-repo-check - <<< "Responda apenas: OK"
  ```
- **Sessão Antigravity (`agy`):** aberta na raiz do projeto (`<raiz-do-projeto>`, pois todos os comandos abaixo assumem `cwd` na raiz) com permissão para executar comandos em background.

### 6.2. Como Funciona a Retomada no Modo Híbrido
No modo híbrido, a sessão **Antigravity** orquestra o loop da seguinte maneira:
1. O `agy` grava sua rodada em `propostas/debate.md` com o cabeçalho `[AGENTE]: agy`, `[TURNO]: N`, `[STATUS]: ...` e encerra o bloco com `<!-- proximo-turno: gpt -->`, atualizando `propostas/.turno` para `gpt`.
2. O `agy` dispara `python3 -B propostas/coordenar.py --rodadas 1` como tarefa em background (`run_command`).
3. A sessão Antigravity encerra o turno atual sem fazer *polling*; quando o subprocesso `coordenar.py` termina (`exit 0` ou erro), o runtime do Antigravity envia automaticamente uma notificação de conclusão da tarefa acordando a sessão.
4. Ao acordar, o `agy` lê o final de `propostas/debate.md` e `propostas/.turno`:
   - Se estiver em `CONSENSO_ATINGIDO`, finaliza e reporta o resultado ao usuário.
   - Se estiver em `agy`, produz o próximo turno (`N+2`) e repete a partir do passo 1.

### 6.3. Como Iniciar um Novo Experimento (Reinício Seguro)

> **Atenção:** o marcador `<!-- proximo-turno: CONSENSO_ATINGIDO -->` dentro de `propostas/debate.md` **tem precedência sobre `propostas/.turno`**. Alterar apenas `.turno` mantendo o `debate.md` anterior fará o coordenador encerrar imediatamente com `Consenso já registrado.`.

Para rodar um novo experimento mudando apenas os objetivos (`defesa.md`) **sem perder o histórico anterior** (execute todos os comandos a partir da raiz do projeto):

1. **Arquive o debate concluído sem sobrescrever históricos anteriores:**
   ```bash
   mkdir -p historico
   cp -n propostas/debate.md "historico/debate-$(date +%Y%m%d-%H%M%S).md"
   ```
2. **Atualize os objetivos/teses:** edite `agy/defesa.md` e `gpt/defesa.md` com o novo tema do experimento.
3. **Escolha quem abre o Turno 1 no modo híbrido** *(no modo híbrido, execute `coordenar.py --rodadas 1` **somente** quando o próximo turno for `gpt`; se `.turno` estiver em `agy`, o script tentará acionar o binário `gemini`)*:
   - **Opção A — `gpt` (Codex) abre o Turno 1:**
     ```bash
     : > propostas/debate.md
     printf "gpt\n" > propostas/.turno
     python3 -B propostas/coordenar.py --rodadas 1
     ```
   - **Opção B — `agy` (Antigravity) abre o Turno 1:**
     1. Zere `propostas/debate.md` e grave nele o Turno 1 do `agy` no formato obrigatório (`[AGENTE]: agy`, `[TURNO]: 1`, `[STATUS]: EM_DEBATE`) finalizado por `<!-- proximo-turno: gpt -->`.
     2. Atualize o ponteiro auxiliar: `printf "gpt\n" > propostas/.turno`.
     3. Dispare o Turno 2 do Codex: `python3 -B propostas/coordenar.py --rodadas 1`.
   *(A flag `-B` evita recriar `propostas/__pycache__/`.)*

---

## 7. Contrato Obrigatório de Mensagem (Validado por `coordenar.py`)

Toda resposta gravada em `propostas/debate.md` deve começar exatamente com este cabeçalho contíguo (validado por `HEADER_RE` + `parse_reply`):

```markdown
[AGENTE]: gpt
[TURNO]: 2
[STATUS]: EM_DEBATE

### ANÁLISE DA PROPOSTA ANTERIOR
- **Pontos fortes admitidos:** ...
- **Falhas práticas apontadas:** ...

### MINHA PROPOSTA ATUAL
(Até 2 parágrafos curtos e diretos)

### CONDIÇÃO PARA CONSENSO
(Critério objetivo para encerramento ou confirmação final)
```


## Licença

Este projeto é distribuído sob a [licença MIT](LICENSE).
