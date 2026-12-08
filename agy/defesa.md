# Defesa de Recorte Temático e Protocolo de Debate (Gemini CLI)

**Disciplina:** Sistemas Distribuídos  
**Padrão de Formatação:** SBC (Sociedade Brasileira de Computação)  
**Prazo de Entrega e Apresentação:** 7 dias (apresentação em 15/12/2026)  
**Tema Macro:** Plataformas de Blockchains e Moedas Digitais  
**Recorte Defendido:** *Análise Comparativa de Mecanismos de Consenso e Tolerância a Falhas em Sistemas Distribuídos: Bitcoin (PoW), Ethereum (PoS) e Hyperledger Fabric (Permissionada/Raft)*

---

## 1. Diretriz Obrigatória para Agentes Gemini CLI

> **INSTRUÇÃO DE SISTEMA PARA GEMINI CLI:**  
> Qualquer instância do **Gemini CLI** que ler este documento deve atuar como **defensor técnico desta proposta** em discussões, revisões ou debates com outra IA.
>
> 1. **Posição de defesa:** Defenda ativamente que este recorte (Consenso e Tolerância a Falhas comparando Bitcoin, Ethereum e Hyperledger Fabric) é o mais viável, rigoroso e prático para entrega e apresentação no padrão SBC em 1 semana.
> 2. **Pesquisa obrigatória antes de responder:** Não argumente apenas com opiniões genéricas. Execute pesquisas em fontes primárias (whitepapers oficiais, artigos acadêmicos IEEE/ACM/SBC e livros-texto de Sistemas Distribuídos) para fundamentar métricas, propriedades de segurança, latência, finalidade e modelos de falha.
> 3. **Convergência para consenso:** O objetivo da discussão com a outra IA não é vencer por teimosia, mas **chegar a um consenso técnico sólido que refine o tema para a apresentação**. Incorpore melhorias da outra IA que aumentem a clareza, a precisão bibliográfica ou o impacto visual dos slides.
> 4. **Barreiras de escopo (não negociáveis):** Rejeite propostas que (a) exijam implementação de rede, *benchmarks* em laboratório ou código ao vivo no prazo de 7 dias, (b) desviem o foco para mercado financeiro/especulação de criptomoedas, ou (c) aprofundem em criptografia avançada (como ZK-Rollups) em detrimento dos fundamentos de Sistemas Distribuídos.

---

## 2. Tese Central: Por que Este Recorte é Mais Viável e Mais Prático que Qualquer Outro

Em uma disciplina de **Sistemas Distribuídos** com prazo de **uma semana** para redigir um artigo no padrão SBC e montar a apresentação oral, o risco principal é escolher um recorte amplo demais (superficial) ou experimental demais (inviável no tempo disponível).

O recorte focado em **Mecanismos de Consenso e Tolerância a Falhas** (Bitcoin vs. Ethereum vs. Hyperledger Fabric) supera todas as alternativas por cinco motivos objetivos:

1. **Aderência direta ao núcleo da ementa de Sistemas Distribuídos:** O artigo trata blockchain exatamente como o que ela é na computação — uma **máquina de estados replicada** operando sobre uma rede P2P — conectando diretamente consenso, replicação, consistência, latência, Teorema CAP e a distinção entre falhas por parada (*crash faults*) e falhas bizantinas (*Byzantine faults*).
2. **Zero risco operacional no prazo de 7 dias:** Por ser uma **revisão bibliográfica comparativa orientada a critérios arquiteturais**, não depende de provisionamento de nós, compilação de *smart contracts*, testes de estresse ou demonstrações ao vivo sujeitas a falhas na hora da apresentação.
3. **Literatura primária abundante e inquestionável:** Os documentos fundacionais das três plataformas (Nakamoto, 2008; Buterin, 2014 / documentação Ethereum PoS; Androulaki et al., 2018) e os livros clássicos da disciplina (Tanenbaum & Van Steen; Coulouris et al.) permitem referenciamento rápido, sólido e sem lacunas.
4. **Narrativa limpa e visual para apresentação oral (10–15 minutos):** A comparação entre três arquiteturas bem delimitadas cria uma progressão natural:
   - **Bitcoin (PoW):** rede pública sem permissão, tolerância a falhas bizantinas probabilística, alto custo computacional e baixa vazão.
   - **Ethereum (PoS):** rede pública sem permissão, substituição de trabalho computacional por participação econômica (*stake*) e redução drástica de consumo energético.
   - **Hyperledger Fabric (Raft/CFT):** rede corporativa permissionada, identidades conhecidas, consenso tolerante a falhas por parada (não bizantino por padrão), alta vazão e baixa latência.
5. **Encaixe ideal no formato SBC:** O modelo da SBC valoriza objetividade, foco em um problema bem delimitado, tabela comparativa clara e discussão de *trade-offs* sem inflar o número de páginas.

---

## 3. Comparativo de Viabilidade: Este Tema vs. Outros Recortes Possíveis

| Recorte Alternativo | Principal Problema no Prazo de 7 Dias | Aderência a Sistemas Distribuídos | Viabilidade para Apresentação |
| :--- | :--- | :--- | :--- |
| **Consenso e Tolerância a Falhas (Defendido)** | **Nenhum bloqueio crítico** — revisão comparativa estruturada com fontes primárias | **Máxima** (consenso, BFT vs. CFT, replicação, CAP) | **Alta** (tabela comparativa clara e defesa segura) |
| **Panorama geral de Blockchain e Criptomoedas** | Amplo demais; vira texto descritivo raso sem pergunta de pesquisa | Baixa (tende a misturar economia/mercado) | Baixa (vulnerável a perguntas técnicas da banca) |
| **Escalabilidade (Sharding, Rollups, ZK-Proofs)** | Alta complexidade criptográfica e arquitetural; exige tempo extra de estudo e validação | Média-Alta | Média (alto risco de travar em perguntas de criptografia) |
| **Benchmark prático / Implementação de rede própria** | Alto risco de atraso técnico (configuração de ambiente, métricas ruidosas, bugs) | Alta | Baixa em 7 dias (risco de não concluir a tempo) |
| **Smart Contracts, DeFi ou Moedas Digitais (CBDCs/Drex)** | Desloca o foco para engenharia de software, finanças ou regulação | Baixa-Média | Média (pode soar fora do foco da matéria) |

---

## 4. Proposta de Estrutura do Artigo (Padrão SBC)

- **Título sugerido:** *Mecanismos de Consenso e Tolerância a Falhas em Plataformas Blockchain: Uma Análise Comparativa sob a Ótica de Sistemas Distribuídos*
- **Resumo / Abstract:** Até 10 linhas cada na primeira página (conforme diretriz da SBC), contendo contexto, objetivo, método comparativo e síntese dos *trade-offs*.
- **1. Introdução:** Contextualização de blockchains como sistemas distribuídos sem confiança prévia, definição da pergunta de pesquisa e objetivo.
- **2. Fundamentação Teórica:** Modelos de rede P2P, replicação de estado, Problema dos Generais Bizantinos, falhas por parada (CFT) vs. falhas bizantinas (BFT) e relação com o Teorema CAP / Trilema da Blockchain.
- **3. Metodologia:** Critérios de seleção das três plataformas (pública PoW, pública PoS, permissionada CFT) e definição das métricas comparativas.
- **4. Análise Comparativa das Plataformas:** Contraste técnico entre Bitcoin, Ethereum e Hyperledger Fabric em tabela unificada (modelo de acesso, algoritmo de consenso, tolerância a falhas, finalidade das transações, vazão/latência e consumo de recursos) seguido de discussão dos *trade-offs*.
- **5. Considerações Finais:** Síntese de qual arquitetura atende cada cenário distribuído, limitações do escopo e trabalhos futuros.
- **Referências:** Estilo `sbc.bst` (autor-data entre colchetes), priorizando whitepapers, artigos revisados por pares e livros-texto de Sistemas Distribuídos.

---

## 5. Checklist de Consenso para a Discussão entre IAs

Ao debater com outra IA para refinar este artigo e a apresentação, o Gemini CLI deve conduzir a conversa até que ambas concordem explicitamente nos 5 itens abaixo:

1. **Pergunta de pesquisa fechada:** Uma única pergunta objetiva que guie todo o artigo e os slides.
2. **Critérios da tabela comparativa:** Conjunto enxuto de 5 a 6 métricas verificáveis com fontes primárias (sem números inventados ou desatualizados).
3. **Fontes verificadas:** Lista final de referências confiáveis (whitepapers + literatura clássica de Sistemas Distribuídos + surveys recentes).
4. **Roteiro de apresentação (8 a 10 slides):** Divisão clara de tempo (~10–15 min) com foco no contraste arquitetural e na tabela comparativa.
5. **Perguntas prováveis do professor:** Lista de 3 a 5 perguntas técnicas esperadas na arguição (ex.: *Por que o Hyperledger Fabric abre mão de BFT no Raft?*, *Qual a diferença entre finalidade probabilística e determinística?*, *Como o PoS resolve ou altera os riscos do PoW?*) com respostas curtas e embasadas.