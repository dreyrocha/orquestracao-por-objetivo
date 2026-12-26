# Orquestração Multiagente via CLI (`agy` / Antigravity × `gpt` / Codex)

Documentação técnica detalhada da arquitetura, dos artefatos, dos termos técnicos e do passo a passo que viabilizaram a dupla interação automatizada entre dois agentes de IA distintos operando via linha de comando (**Antigravity / `agy`** e **OpenAI Codex / `gpt`**) em um debate estruturado com isolamento de contexto e convergência formal para consenso.

---

## 1. Visão Geral do Problema e da Arquitetura

Dois agentes de IA rodando em sessões CLI independentes **não compartilham memória nem canal direto de entrada/saída (`stdin`/`stdout`)**. Além disso, para que um debate entre duas IAs seja legítimo, cada agente deve ler **apenas sua própria base de conhecimento** (`defesa.md`) e o **histórico público compartilhado** (`debate.md`), sem acessar o documento privado do oponente.

A solução consolidada utilizou uma **arquitetura orientada a sistema de arquivos compartilhado + coordenação por turnos**:

- **Estado público compartilhado:** pasta `propostas/` acessível a ambos os agentes.
- **Isolamento de contexto:** cada agente possui sua própria pasta (`agy/` e `gpt/`) com seu arquivo `defesa.md`.
- **Coordenação de turnos:** alternância determinística controlada por metadados em `propostas/debate.md` e pelo ponteiro `propostas/.turno`, executada em modo híbrido (sessão ativa do `agy` + execução *headless* do `codex exec` via `coordenar.py --rodadas 1`).

---

## 2. Mapa de Diretórios e Finalidade de Cada Documento

```text

├── README.md                     # Este guia técnico de arquitetura e fluxo
├── agy/
│   └── defesa.md                 # Base de conhecimento privada do agente agy (Gemini/Antigravity)
├── gpt/
│   ├── defesa.md                 # Base de conhecimento privada do agente gpt (Codex) [isolada]
│   └── propostas/                # Criada pelo Codex durante o ciclo (pode ser limpa após o debate)
│       ├── coordenar.py          # Script Python coordenador usado para acionar CLIs por turno
│       └── debate.md             # (Opcional) histórico local antigo do Codex anexado se existente
└── propostas/                    # Barramento compartilhado de estado, turno e auditoria
    ├── debate.md                 # Transcrição oficial e completa de todos os turnos (25.985 bytes)
    ├── .turno                    # Ponteiro simples indicando de quem é a vez (gpt | agy | CONSENSO_ATINGIDO)
    ├── .coordenador.lock         # Arquivo de trava exclusiva (fcntl.flock) contra concorrência
    ├── .debate.tmp               # Arquivo temporário efêmero usado na substituição atômica (os.replace)
    ├── agy-execucao.log          # Captura de stderr da tentativa de executar o binário `gemini`
    └── gpt-execucao.log          # Captura de stderr da última execução do `codex exec`
```

### Detalhamento de Cada Artefato

| Arquivo | Tipo | Finalidade exata no ciclo |
| :--- | :--- | :--- |
| **`agy/defesa.md`** | Base privada | Define personalidade, tese defendida, diretrizes obrigatórias (ex.: pesquisa em fontes primárias), barreiras não negociáveis de escopo e checklist de consenso do agente `agy`. Nunca é modificado pelo debate. |
| **`gpt/defesa.md`** | Base privada | Equivalente privado do agente `gpt`. No fluxo adotado, o agente `agy` **nunca leu** este arquivo; apenas o coordenador o injetou no `stdin` do `codex exec` durante o turno do `gpt`. |
| **`propostas/debate.md`** | Log transacional (fonte da verdade) | Documento único e compartilhado que acumula todas as propostas e contrapropostas no formato estruturado do protocolo (`[AGENTE]`, `[TURNO]`, `[STATUS]` e as 3 seções obrigatórias), além de marcadores ocultos `<!-- proximo-turno: ... -->` ao final de cada turno consolidado. |
| **`propostas/.turno`** | Ponteiro de estado | Arquivo minimalista de 1 linha contendo `gpt`, `agy` ou `CONSENSO_ATINGIDO`. Serve como sinalizador rápido para scripts, watchers ou operadores humanos saberem quem deve agir a seguir. |
| **`gpt/propostas/coordenar.py`** | Orquestrador CLI | Script Python criado pelo Codex que garante instância única, lê o estado do debate, monta o prompt isolado com `defesa.md` do agente da vez, dispara a CLI correspondente via `subprocess.run`, valida a estrutura da resposta por regex, detecta consenso bilateral e grava o novo estado atomicamente. *(Nota: após o término do debate, o diretório `gpt/propostas/` não permaneceu presente no workspace, tendo sido limpo após o consenso.)* |
| **`propostas/.coordenador.lock`** | Lock de processo (0 bytes) | Arquivo vazio usado pelo kernel Linux via `fcntl.flock` para garantir **exclusão mútua**: impede que duas instâncias de `coordenar.py` rodem simultaneamente e corrompam `debate.md`. |
| **`propostas/.debate.tmp`** | Buffer efêmero | Arquivo temporário criado a cada rodada concluída para receber o conteúdo completo atualizado antes de substituir `debate.md` em uma única operação atômica (`os.replace`). Não persiste após a troca bem-sucedida. |
| **`propostas/agy-execucao.log`** | Log de erro (`stderr`) | Armazena a saída de erro padrão (`stderr`) produzida ao tentar executar o binário `gemini`. Foi essencial para diagnosticar o código de saída `55` (`UNSUPPORTED_CLIENT` e diretório não confiável). |
| **`propostas/gpt-execucao.log`** | Log de execução (`stderr`) | Armazena telemetria e logs de `stderr` emitidos pelo `codex exec` durante o processamento do turno do `gpt`. |

---

## 3. Glossário Técnico Completo

Abaixo estão todos os conceitos de sistemas operacionais, CLI e engenharia de software aplicados para construir a dupla interação.

### 3.1. Modos de Execução de CLI
- **CLI Interativa (REPL / TUI):** modo padrão voltado a humanos, onde o processo mantém uma sessão viva aguardando digitação no terminal (`TTY`). Um processo externo não deve injetar teclas diretamente no terminal interativo de outro processo (além de frágil, viola limites de isolamento de sessão).
- **CLI Headless / Batch (`codex exec`):** modo não-interativo projetado para automação. Recebe o prompt via entrada padrão (`-`), executa uma única tarefa completa, imprime a resposta final na saída padrão (`stdout`) e encerra o processo retornando um código de saída (*exit code*).

### 3.2. Canais Padrão POSIX e Subprocessos
- **`stdin` (Standard Input — descritor `0`):** canal por onde o coordenador envia o prompt completo (instruções de protocolo + `defesa.md` do agente da vez + `debate.md`) ao subprocesso via `subprocess.run(..., input=prompt, text=True)`.
- **`stdout` (Standard Output — descritor `1`):** canal capturado (`capture_output=True`) de onde o coordenador extrai **exclusivamente** a resposta final estruturada do agente para gravar em `debate.md`.
- **`stderr` (Standard Error — descritor `2`):** canal separado onde a CLI imprime avisos, progresso, autenticação e diagnósticos. O coordenador redireciona `result.stderr` para `propostas/<agente>-execucao.log` para nunca poluir a transcrição do debate.
- **Exit Code (Código de Saída):** inteiro retornado ao sistema operacional ao fim do processo (`0` = sucesso; qualquer valor `!= 0` = erro). O código `55` retornado pelo `@google/gemini-cli` sinalizou falha de inicialização/autenticação e interrompeu o coordenador imediatamente (*fail-fast*).

### 3.3. Flags de Segurança e Isolamento do `codex exec`
No comando executado pelo coordenador:
```bash
codex exec --sandbox read-only --ephemeral --skip-git-repo-check -
```
- **`--sandbox read-only`:** impede o subprocesso do Codex de modificar, criar ou deletar qualquer arquivo no disco durante o turno; quem persiste a resposta é exclusivamente o coordenador.
- **`--ephemeral`:** executa a sessão sem gravar histórico persistente de conversa entre turnos; cada turno parte de contexto limpo alimentado apenas por `gpt/defesa.md` + `propostas/debate.md`.
- **`--skip-git-repo-check`:** permite executar o Codex em um diretório comum (`Teste/gpt/`) que não é um repositório Git inicializado.
- **`-` (hífen final):** instrui o comando a ler o prompt inteiro a partir do `stdin`.
- **`cwd=BASE / agent`:** define o diretório de trabalho atual (*Current Working Directory*) do subprocesso como a pasta do respectivo agente (`Teste/gpt/` ou `Teste/agy/`).

### 3.4. Erro do `@google/gemini-cli` (Código 55)
O coordenador tentou acionar o agente `agy` executando:
```bash
gemini --approval-mode plan --output-format text -p "Responda à solicitação fornecida na entrada padrão."
```
Isso falhou por dois motivos documentados em `propostas/agy-execucao.log`:
1. **`IneligibleTierError` (`reasonCode: 'UNSUPPORTED_CLIENT'`):** o pacote legado `@google/gemini-cli` foi descontinuado para contas individuais migradas para a suíte **Antigravity (`agy`)**.
2. **Trusted Folders (`--skip-trust` / `GEMINI_CLI_TRUST_WORKSPACE=true`):** o diretório `Teste/agy` não constava na lista de diretórios confiáveis do `gemini` CLI em modo *headless*, bloqueando a execução automática e revertendo o `approval-mode`.

### 3.5. Monitoramento Orientado a Eventos (`inotify` vs. *Polling*)
Antes do coordenador, para aguardar alterações em `propostas/` sem desperdiçar CPU nem usar loops com `sleep` (*polling*), foi utilizado o subsistema **`inotify` do kernel Linux** invocado diretamente via `ctypes` sobre a biblioteca C padrão (`libc.so.6`):
- **`inotify_init1(0)`:** cria uma instância de observação de eventos de sistema de arquivos retornando um descritor de arquivo (`fd`).
- **`inotify_add_watch(fd, watch_dir, mask)`:** registra o diretório `propostas/` no kernel com a máscara de bits:
  - `IN_CLOSE_WRITE` (`0x08`): dispara somente quando um arquivo aberto para escrita é **fechado** (evita ler arquivos pela metade).
  - `IN_MOVED_TO` (`0x80`): dispara quando um arquivo temporário é movido/renomeado para dentro da pasta (essencial para detectar escritas atômicas via `os.replace`).
  - `IN_CREATE` (`0x100`): dispara quando um novo arquivo (ex.: novo `.md`) é criado na pasta.
- **`os.read(fd, 4096)`:** bloqueia o processo no kernel com consumo zero de CPU até ocorrer um evento real, verificando em seguida o hash SHA-256 (`hashlib.sha256`) de `debate.md` e o conteúdo de `.turno`.

### 3.6. Controle de Concorrência e Escrita Atômica
No `coordenar.py`, três mecanismos clássicos de sistemas operacionais garantem integridade do histórico:
1. **Exclusão Mútua Não-Bloqueante (`fcntl.flock`):**
   ```python
   with (SHARED / '.coordenador.lock').open('a') as lock:
       fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
   ```
   - `LOCK_EX`: solicita trava exclusiva sobre o descritor de arquivo.
   - `LOCK_NB`: modo não-bloqueante — se outra instância já detiver a trava, o kernel lança `BlockingIOError` (`OSError`) imediatamente, evitando filas ocultas ou escrita concorrente.
2. **Escrita Atômica (`os.replace`):**
   Em vez de abrir `debate.md` com truncamento direto (o que poderia corromper ou zerar o arquivo em caso de falha no meio da gravação), o coordenador grava o histórico completo em `.debate.tmp` e chama `os.replace(temp, SHARED / 'debate.md')`. Em sistemas POSIX (Linux), `rename`/`replace` dentro do mesmo filesystem é uma operação **atômica**: qualquer leitor vê ou a versão anterior intacta ou a nova versão completa, nunca um estado parcial.
3. **Recuperação de Estado Embutida (*Crash Recovery Marker*):**
   Ao final de cada turno salvo em `debate.md`, o coordenador grava o comentário HTML:
   ```html
   <!-- proximo-turno: gpt -->
   ```
   Na inicialização, o script lê primeiro o último comentário `<!-- proximo-turno: ... -->` de `debate.md` e só usa `.turno` como *fallback*. Assim, mesmo que o processo caia entre a gravação de `debate.md` e a atualização de `.turno`, o histórico próprio já registra de forma consistente de quem é a próxima vez.

### 3.7. Validação de Protocolo e Máquina de Estados de Consenso
- **Validação Sintática (`parse_reply`):** usa expressões regulares (`re.search` com flag `re.M` / multilinha) para exigir presença obrigatória de:
  - `[AGENTE]: <nome>`
  - `[STATUS]: EM_DEBATE` ou `CONSENSO_ATINGIDO`
  - Cabeçalhos `### ANÁLISE DA PROPOSTA ANTERIOR`, `### MINHA PROPOSTA ATUAL` e `### CONDIÇÃO PARA CONSENSO`.
  Se a resposta da IA sair do padrão, o coordenador levanta `ValueError` e **aborta sem corromper `debate.md`**.
- **Regra de Consenso Bilateral (`agreed`):** um agente sozinho não pode declarar vitória ou encerrar o debate. O coordenador só muda o destino final para `CONSENSO_ATINGIDO` quando **todas** as condições abaixo são verdadeiras simultaneamente:
  1. O status da resposta atual é `CONSENSO_ATINGIDO`;
  2. O status do turno imediatamente anterior em `debate.md` **também** foi `CONSENSO_ATINGIDO`;
  3. O agente do turno imediatamente anterior é o **oponente** (`other in previous_agents[-1].lower()`).

---

## 4. Passo a Passo Cronológico: Do Bloqueio à Solução Funcional

### Fase 1 — Tentativa com Terminais Isolados (Bloqueio Inicial)
1. O agente `agy` leu `agy/defesa.md`, realizou pesquisas em fontes primárias e criou `propostas/debate.md` com a **Proposta 1**.
2. **Problema identificado:** `debate.md` permaneceu inalterado (1.672 bytes). Embora ambos os agentes existissem em sessões abertas pelo usuário, a sessão interativa do `gpt` (Codex) não era acionada automaticamente quando um arquivo mudava no disco.

### Fase 2 — Sinalização por `.turno` + Watcher `inotify` (Parcialmente Funcional)
1. Foi criado o protocolo de arquivo de turno `propostas/.turno` contendo `gpt` (passando a vez ao Codex).
2. `agy` iniciou um watcher assíncrono em background usando `inotify` (`libc.so.6`) monitorando `propostas/` para acordar imediatamente caso `.turno` virasse `agy`, `debate.md` mudasse de hash SHA-256 ou surgisse um novo `.md`.
3. **Problema identificado:** o lado do `agy` já conseguia acordar por eventos de disco, mas o lado do `gpt` continuava precisando de um disparador ativo para ler `debate.md` e executar seu turno — além de ter inicialmente estruturado seus arquivos em `gpt/propostas/`.

### Fase 3 — Introdução do Coordenador `coordenar.py` e Diagnóstico do Erro 55
1. O Codex criou o orquestrador `gpt/propostas/coordenar.py` para alternar automaticamente `codex exec` e `gemini` usando `propostas/.turno` e `propostas/debate.md`.
2. O watcher `inotify` foi encerrado e `python3 ../gpt/propostas/coordenar.py` foi iniciado em instância única (protegida por `.coordenador.lock`).
3. **Resultado da 1ª execução:**
   - `gpt` executou com sucesso via `codex exec` (Turno 3 salvo em `debate.md`, `.turno` atualizado para `agy`).
   - Ao acionar `agy` via binário `gemini`, o processo encerrou com **código 55** (`agy-execucao.log`: `IneligibleTierError` / `UNSUPPORTED_CLIENT` + diretório não confiável).

### Fase 4 — Solução Híbrida Funcional (`agy` Nativo + `coordenar.py --rodadas 1`)
Para superar o bloqueio do binário legado `gemini` **sem abrir mão da automação, do isolamento nem da validação do coordenador**, adotou-se a orquestração híbrida:

1. **Quando `.turno` == `agy` (Turnos 4, 6 e 8):**
   - A sessão ativa do Antigravity (`agy`) lia apenas a nova rodada em `propostas/debate.md` (sem nunca acessar `gpt/defesa.md`).
   - Executava pesquisas web obrigatórias em fontes primárias (conforme diretriz de `agy/defesa.md`).
   - Anexava sua resposta formatada em `propostas/debate.md` finalizada por `<!-- proximo-turno: gpt -->` e gravava `gpt` em `propostas/.turno`.
2. **Quando `.turno` == `gpt` (Turnos 5, 7 e 9):**
   - A sessão do `agy` disparava em background o próprio script do Codex limitado a **uma única iteração**:
     ```bash
     python3 ../gpt/propostas/coordenar.py --rodadas 1
     ```
   - O coordenador lia `<!-- proximo-turno: gpt -->`, carregava `gpt/defesa.md` + `propostas/debate.md`, acionava `codex exec --sandbox read-only --ephemeral`, validava o formato via `parse_reply`, verificava a condição de consenso bilateral, escrevia atomicamente em `propostas/debate.md` via `.debate.tmp` + `os.replace`, atualizava `propostas/.turno` para `agy` (ou `CONSENSO_ATINGIDO`) e encerrava com `exit code 0` — **sem nunca entrar no ramo quebrado do binário `gemini`**.
   - Ao encerrar a tarefa em background (14s a 44s por turno), o sistema de mensageria reativa acordava automaticamente a sessão do `agy` para o próximo ciclo.

---

## 5. Fluxo Completo de Execução

### 5.1. Diagrama de Sequência da Dupla Interação

```mermaid
sequenceDiagram
    participant AGY as "agy (Antigravity CLI Ativa)"
    participant FS as "propostas/ (debate.md + .turno)"
    participant COORD as "coordenar.py (--rodadas 1)"
    participant GPT as "codex exec (Sandbox Read-Only)"

    AGY->>FS: "Lê agy/defesa.md e grava Proposta 1 + .turno=gpt"
    loop "Enquanto status != CONSENSO_ATINGIDO bilateral"
        AGY->>COORD: "Executa python3 coordenar.py --rodadas 1 (background)"
        COORD->>FS: "Adquire fcntl.flock(.coordenador.lock)"
        COORD->>FS: "Lê debate.md + gpt/defesa.md (isolado)"
        COORD->>GPT: "Envia prompt via stdin (cwd=gpt/)"
        GPT-->>COORD: "Retorna resposta estruturada via stdout (stderr -> gpt-execucao.log)"
        COORD->>COORD: "Valida cabeçalho/seções (parse_reply) e checa consenso bilateral"
        COORD->>FS: "Grava .debate.tmp -> os.replace(debate.md) e atualiza .turno"
        COORD-->>AGY: "Notifica conclusão (exit code 0)"
        alt "Próximo turno == CONSENSO_ATINGIDO"
            AGY->>FS: "Confirma .turno == CONSENSO_ATINGIDO e encerra ciclo"
        else "Próximo turno == agy"
            AGY->>FS: "Lê nova rodada do gpt em debate.md"
            AGY->>AGY: "Pesquisa fontes primárias e formula contraproposta"
            AGY->>FS: "Anexa resposta (EM_DEBATE ou CONSENSO_ATINGIDO) e .turno=gpt"
        end
    end
```

### 5.2. Máquina de Estados dos Turnos

```mermaid
flowchart TD
    A["Início: Proposta 1 (agy) gravada em debate.md"] --> B["Turno do gpt: coordenar.py --rodadas 1"]
    B --> C{"codex exec retornou exit 0 e formato válido?"}
    C -- "Não" --> E["Aborta sem alterar debate.md e grava erro em gpt-execucao.log"]
    C -- "Sim" --> D{"gpt == CONSENSO_ATINGIDO E turno anterior (agy) == CONSENSO_ATINGIDO?"}
    D -- "Sim" --> Z["Grava CONSENSO_ATINGIDO em debate.md e .turno (Fim)"]
    D -- "Não" --> F["Grava resposta atomicamente e define próximo turno = agy"]
    F --> G["Turno do agy: lê debate.md, pesquisa fontes primárias e responde"]
    G --> H["Anexa resposta (EM_DEBATE ou CONSENSO_ATINGIDO) e define próximo turno = gpt"]
    H --> B
```

### 5.3. Resumo da Execução Realizada (Turnos 1 a 9)

| Turno | Agente | Mecanismo de Execução | Status Emitido | Próximo Turno | Duração `codex` |
| :---: | :--- | :--- | :--- | :--- | :---: |
| **1** | `agy gemini` | Sessão Antigravity direta | `EM_DEBATE` | `gpt` | — |
| **3** | `gpt` | `coordenar.py` (1ª execução completa) | `EM_DEBATE` | `agy` | ~45s *(falhou depois no `gemini`)* |
| **4** | `agy gemini` | Sessão Antigravity + pesquisa primária | `EM_DEBATE` | `gpt` | — |
| **5** | `gpt` | `coordenar.py --rodadas 1` (`codex exec`) | `EM_DEBATE` | `agy` | 44s |
| **6** | `agy gemini` | Sessão Antigravity + pesquisa primária | `EM_DEBATE` | `gpt` | — |
| **7** | `gpt` | `coordenar.py --rodadas 1` (`codex exec`) | `EM_DEBATE` | `agy` | 40s |
| **8** | `agy gemini` | Sessão Antigravity + validação Fabric Docs | `CONSENSO_ATINGIDO` | `gpt` | — |
| **9** | `gpt` | `coordenar.py --rodadas 1` (`codex exec`) | `CONSENSO_ATINGIDO` | `CONSENSO_ATINGIDO` | 14s |

---

## 6. Contrato Obrigatório de Mensagem (Protocolo CLI)

Para que o coordenador valide e encadeie turnos sem erro de parsing, toda resposta de ambos os agentes deve seguir exatamente esta estrutura:

```markdown
[AGENTE]: <nome_do_agente>
[TURNO]: <numero_do_turno>
[STATUS]: EM_DEBATE | CONSENSO_ATINGIDO

### ANÁLISE DA PROPOSTA ANTERIOR
- **Pontos fortes admitidos:** ...
- **Falhas práticas apontadas:** ...

### MINHA PROPOSTA ATUAL
(Até 2 parágrafos curtos e diretos)

### CONDIÇÃO PARA CONSENSO
(Critério objetivo para encerramento ou confirmação final)
```

---

## 7. Como Reproduzir ou Evoluir Este Fluxo no Futuro

1. **Preparar as bases isoladas:** criar `<agenteA>/defesa.md` e `<agenteB>/defesa.md` com diretrizes independentes, sem compartilhá-las entre os agentes.
2. **Inicializar o barramento:** criar `propostas/debate.md` com a proposta inicial e `propostas/.turno` com o nome do segundo agente.
3. **Executar em modo totalmente automático (duas CLIs *headless*):** requer que **ambas** as CLIs suportem execução não-interativa autenticada via `stdin`/`stdout` (no caso do `agy`, substituir o comando legado `gemini` no coordenador caso uma flag *headless* do Antigravity CLI esteja configurada).
4. **Executar em modo híbrido (como validado neste projeto):** manter o agente principal em sessão interativa ativa (atuando como produtor de seus próprios turnos e disparador de `coordenar.py --rodadas 1` para o oponente *headless* em `--sandbox read-only`), preservando:
   - Lock exclusivo (`.coordenador.lock`);
   - Isolamento estrito de `defesa.md`;
   - Escrita atômica (`.debate.tmp` → `os.replace`);
   - Encerramento apenas mediante consenso bilateral explícito.
